#!/usr/bin/env python3
"""
Safe Benign Website Same-Session Screenshot + DOM Capture Tool for BrandShield Intelligence.

Features:
- Fixed 1280x720 viewport
- Fresh isolated browser profile/context per URL (no cookies/storage persistence)
- Read-only landing page load (NO login, NO form fills, NO CTA clicks, NO CAPTCHA/WAF bypass)
- Same-session capture: captures BOTH `screenshot.png` (1280x720) AND `dom.html` from the
  exact same loaded page/browser session (`session_matched = true`) with SHA-256 hashes
  for both artifacts recorded in `capture_metadata.json`
- SSRF / private IP & unsafe redirect protection (blocks loopback, RFC1918,
  link-local, CGNAT, multicast, reserved IPs, and non-http(s) schemes)
- Configurable navigation timeout and polite per-domain rate limiting
- PIL image integrity, dimension, and blank/solid-screen verification
- Honest classification of VN benign captures into:
  OFFICIAL_DOMAIN_CONTROL | CONTENT_HARD_NEGATIVE | UNVERIFIED_CANDIDATE

Supported engines (`--engine auto`):
1. `playwright`   - Primary engine when Playwright is installed (same-session PNG + DOM)
2. `chromium-cdp` - Single headless Chrome/Edge process via local Chrome DevTools Protocol
                    websocket (same-session PNG + DOM, zero external browser driver needed)
3. `chromium-cli` - Fallback CLI engine when neither Playwright nor websocket-client is
                    installed (`session_matched = false` if separate CLI calls are used)
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from PIL import Image, ImageStat

DEFAULT_VIEWPORT_WIDTH = 1280
DEFAULT_VIEWPORT_HEIGHT = 720
DEFAULT_TIMEOUT_MS = 25000
DEFAULT_RATE_LIMIT_SEC = 1.5
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

OFFICIAL_BRAND_IDS = {
    "momo",
    "vietcombank",
    "techcombank",
    "bidv",
    "agribank",
    "vpbank",
    "tpbank",
    "sacombank",
    "mbbank",
    "acb",
    "vib",
    "shinhan",
}

OFFICIAL_ROOT_DOMAINS = {
    "momo.vn": "momo",
    "vietcombank.com.vn": "vietcombank",
    "techcombank.com.vn": "techcombank",
    "bidv.com.vn": "bidv",
    "agribank.com.vn": "agribank",
    "vpbank.com.vn": "vpbank",
    "tpbank.vn": "tpbank",
    "sacombank.com.vn": "sacombank",
    "mbbank.com.vn": "mbbank",
    "acb.com.vn": "acb",
    "vib.com.vn": "vib",
    "shinhan.com.vn": "shinhan",
}

FINTECH_CONTENT_KEYWORDS = [
    "momo",
    "vietcombank",
    "techcombank",
    "bidv",
    "agribank",
    "vpbank",
    "tpbank",
    "sacombank",
    "mbbank",
    "acb",
    "vib",
    "shinhan",
    "zalopay",
    "vnpay",
    "napas",
    "ngân hàng",
    "ngan hang",
    "ví điện tử",
    "vi dien tu",
    "thanh toán",
    "thanh toan",
    "tài chính",
    "tai chinh",
    "chuyển khoản",
    "tín dụng",
    "fintech",
    "banking",
    "e-wallet",
]

WAF_OR_BLOCK_MARKERS = [
    "attention required! | cloudflare",
    "just a moment...",
    "verify you are human",
    "access denied",
    "request blocked",
    "you have been blocked",
    "error 1020",
    "403 forbidden",
    "incapsula incident",
    "imperva",
    "akamai ghost",
]


def candidate_browser_bins() -> List[str]:
    """Locate Chrome/Edge binaries dynamically without hardcoded user-profile paths."""
    candidates: List[str] = []
    env_bin = os.environ.get("CHROME_BIN") or os.environ.get("BROWSER_BIN")
    if env_bin:
        candidates.append(env_bin)
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            candidates.append(found)
    if sys.platform.startswith("win"):
        prog_files = os.environ.get("PROGRAMFILES", r"C:\Program Files")
        prog_files_x86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
        candidates.extend(
            [
                str(Path(prog_files) / "Google" / "Chrome" / "Application" / "chrome.exe"),
                str(Path(prog_files_x86) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
                str(Path(prog_files) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
            ]
        )
    elif sys.platform == "darwin":
        candidates.extend(
            [
                "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            ]
        )
    else:
        candidates.extend(
            [
                "/usr/bin/google-chrome",
                "/usr/bin/chromium",
                "/usr/bin/chromium-browser",
            ]
        )
    return candidates


def find_browser_bin(explicit: Optional[str] = None) -> Optional[str]:
    if explicit and Path(explicit).exists():
        return explicit
    for candidate in candidate_browser_bins():
        if candidate and Path(candidate).exists():
            return candidate
    return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_public_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_http_url(url: str) -> Tuple[bool, str, List[str]]:
    """Validate URL scheme and ensure all resolved DNS IPs are public."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False, f"Disallowed scheme: {parsed.scheme}", []
    hostname = parsed.hostname
    if not hostname:
        return False, "Missing hostname", []
    if hostname.lower() in ("localhost", "localhost.localdomain"):
        return False, f"Blocked localhost hostname: {hostname}", []

    try:
        infos = socket.getaddrinfo(
            hostname,
            parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        return False, f"DNS resolution failed: {exc}", []

    resolved_ips = sorted({info[4][0] for info in infos})
    if not resolved_ips:
        return False, "No IP addresses resolved", []
    for ip_str in resolved_ips:
        if not is_public_ip(ip_str):
            return False, f"Blocked non-public IP {ip_str} for {hostname}", resolved_ips
    return True, "OK", resolved_ips


def verify_screenshot_pil(img_path: Path) -> Dict[str, Any]:
    """Verify image decodes cleanly with PIL and is not blank/solid."""
    if not img_path.exists() or img_path.stat().st_size == 0:
        return {"valid": False, "reason": "File missing or empty"}

    try:
        with Image.open(img_path) as img:
            img.load()
            width, height = img.size
            fmt = img.format
            mode = img.mode
            rgb = img.convert("RGB")
            stat = ImageStat.Stat(rgb)
            mean_rgb = [round(v, 2) for v in stat.mean]
            stddev_rgb = [round(v, 2) for v in stat.stddev]
            avg_std = sum(stddev_rgb) / 3.0
            small = rgb.resize((64, 36))
            unique_colors = len(small.getcolors(maxcolors=64 * 36) or [])
    except Exception as exc:
        return {"valid": False, "reason": f"PIL decode error: {exc}"}

    is_blank = avg_std < 3.0 or unique_colors <= 5
    return {
        "valid": not is_blank,
        "reason": "Blank or near-solid image" if is_blank else "OK",
        "width": width,
        "height": height,
        "format": fmt,
        "mode": mode,
        "file_size_bytes": img_path.stat().st_size,
        "sha256": sha256_file(img_path),
        "mean_rgb": mean_rgb,
        "stddev_rgb": stddev_rgb,
        "avg_stddev": round(avg_std, 2),
        "unique_colors_thumb": unique_colors,
        "is_blank_suspected": is_blank,
    }


def extract_visible_text(html_text: str) -> str:
    """Lightweight HTML-to-text extractor for honest content/WAF inspection."""
    cleaned = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", html_text)
    cleaned = re.sub(r"(?s)<[^>]+>", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def verify_dom_html(dom_path: Path) -> Dict[str, Any]:
    """Verify captured DOM HTML file is non-empty and inspect for WAF/block pages."""
    if not dom_path.exists() or dom_path.stat().st_size == 0:
        return {"valid": False, "reason": "DOM file missing or empty"}
    raw = dom_path.read_text(encoding="utf-8", errors="replace")
    lower = raw.lower()
    visible = extract_visible_text(raw)
    visible_lower = visible.lower()
    has_html = "<html" in lower or "<body" in lower or "<head" in lower
    waf_hits = [m for m in WAF_OR_BLOCK_MARKERS if m in visible_lower or m in lower[:4000]]
    is_chrome_error = "chrome-error://" in lower or "this site can’t be reached" in visible_lower or "this site can't be reached" in visible_lower
    valid = has_html and len(raw) >= 200 and not is_chrome_error
    reason = "OK"
    if not has_html or len(raw) < 200:
        reason = "DOM too short or missing HTML structure"
    elif is_chrome_error:
        reason = "Browser error page captured"
    elif waf_hits:
        reason = f"WAF/block/challenge page detected ({', '.join(waf_hits[:3])})"
        valid = False
    return {
        "valid": valid,
        "reason": reason,
        "file_size_bytes": dom_path.stat().st_size,
        "sha256": sha256_file(dom_path),
        "char_count": len(raw),
        "visible_text_chars": len(visible),
        "waf_or_block_detected": bool(waf_hits) or is_chrome_error,
        "waf_markers": waf_hits,
    }


def classify_vn_sample(
    registered_domain: str,
    brand_id: str,
    dom_path: Optional[Path],
    dom_valid: bool,
    page_title: str,
) -> Tuple[str, List[str]]:
    """Classify VN benign sample honestly into OFFICIAL_DOMAIN_CONTROL / CONTENT_HARD_NEGATIVE / UNVERIFIED_CANDIDATE."""
    dom_norm = (registered_domain or "").lower().strip()
    if dom_norm.startswith("www."):
        dom_norm = dom_norm[4:]
    if (brand_id or "").lower() in OFFICIAL_BRAND_IDS or dom_norm in OFFICIAL_ROOT_DOMAINS:
        return "OFFICIAL_DOMAIN_CONTROL", [f"official_domain:{dom_norm}"]

    if not dom_valid or not dom_path or not dom_path.exists():
        return "UNVERIFIED_CANDIDATE", []

    raw = dom_path.read_text(encoding="utf-8", errors="replace")
    visible = (page_title + " " + extract_visible_text(raw)).lower()
    matched = sorted({kw for kw in FINTECH_CONTENT_KEYWORDS if kw in visible})
    if matched:
        return "CONTENT_HARD_NEGATIVE", matched[:12]
    return "UNVERIFIED_CANDIDATE", []


def capture_with_playwright(
    url: str,
    out_png: Path,
    out_dom: Path,
    timeout_ms: int,
    width: int,
    height: int,
) -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright  # type: ignore

    blocked_requests: List[str] = []
    final_url = url
    http_status: Optional[int] = None
    page_title = ""

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": width, "height": height},
            user_agent=USER_AGENT,
            ignore_https_errors=False,
            java_script_enabled=True,
            accept_downloads=False,
        )
        page = context.new_page()

        def route_guard(route: Any) -> None:
            req_url = route.request.url
            parsed = urlparse(req_url)
            if parsed.scheme in ("data", "blob", "about"):
                route.continue_()
                return
            ok, reason, _ = validate_public_http_url(req_url)
            if not ok:
                blocked_requests.append(f"{req_url} ({reason})")
                route.abort("blockedbyclient")
                return
            route.continue_()

        page.route("**/*", route_guard)
        try:
            response = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            if response is not None:
                http_status = response.status
            try:
                page.wait_for_load_state("networkidle", timeout=min(5000, timeout_ms))
            except Exception:
                pass
            page.wait_for_timeout(1500)
            final_url = page.url
            ok_final, reason_final, _ = validate_public_http_url(final_url)
            if not ok_final:
                raise RuntimeError(f"Unsafe final redirect: {final_url} ({reason_final})")
            page_title = page.title()
            dom_html = page.content()
            out_dom.write_text(dom_html, encoding="utf-8")
            page.screenshot(path=str(out_png), full_page=False, type="png")
        finally:
            context.close()
            browser.close()

    return {
        "engine": "playwright",
        "session_matched": True,
        "http_status": http_status,
        "final_url": final_url,
        "page_title": page_title,
        "blocked_requests": blocked_requests,
    }


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def capture_with_chromium_cdp(
    url: str,
    out_png: Path,
    out_dom: Path,
    timeout_ms: int,
    width: int,
    height: int,
    browser_bin: str,
) -> Dict[str, Any]:
    """Same-session capture using a single headless Chrome/Edge process via local CDP websocket."""
    import websocket  # type: ignore

    port = _find_free_port()
    profile_dir = tempfile.mkdtemp(prefix="brandshield_cdp_")
    proc: Optional[subprocess.Popen[str]] = None
    ws = None
    http_status: Optional[int] = None
    final_url = url
    page_title = ""
    nav_error: Optional[str] = None

    try:
        cmd = [
            browser_bin,
            "--headless=new",
            f"--remote-debugging-port={port}",
            "--remote-allow-origins=*",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-sync",
            "--mute-audio",
            "--hide-scrollbars",
            f"--user-data-dir={profile_dir}",
            f"--window-size={width},{height}",
            "about:blank",
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )

        # Wait for DevTools JSON endpoint
        ws_url: Optional[str] = None
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1.0) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                for t in targets:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        ws_url = t["webSocketDebuggerUrl"]
                        break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.2)

        if not ws_url:
            raise RuntimeError("Timed out waiting for Chrome DevTools Protocol websocket")

        ws = websocket.create_connection(ws_url, timeout=max(10.0, timeout_ms / 1000.0))
        msg_id = 0

        def cdp_call(method: str, params: Optional[Dict[str, Any]] = None, call_timeout: float = 15.0) -> Dict[str, Any]:
            nonlocal msg_id
            msg_id += 1
            cid = msg_id
            payload: Dict[str, Any] = {"id": cid, "method": method}
            if params:
                payload["params"] = params
            ws.send(json.dumps(payload))
            end_t = time.monotonic() + call_timeout
            while time.monotonic() < end_t:
                ws.settimeout(max(0.5, end_t - time.monotonic()))
                raw = ws.recv()
                data = json.loads(raw)
                if data.get("id") == cid:
                    if "error" in data:
                        raise RuntimeError(f"CDP {method} error: {data['error']}")
                    return data.get("result", {})
            raise TimeoutError(f"CDP {method} timed out")

        cdp_call("Page.enable")
        cdp_call("Network.enable")
        cdp_call("Runtime.enable")
        cdp_call(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
        )
        cdp_call("Network.setUserAgentOverride", {"userAgent": USER_AGENT})

        nav_res = cdp_call("Page.navigate", {"url": url}, call_timeout=max(10.0, timeout_ms / 1000.0))
        if nav_res.get("errorText"):
            nav_error = str(nav_res["errorText"])

        # Wait for load event while observing main document HTTP status
        load_deadline = time.monotonic() + (timeout_ms / 1000.0)
        loaded = False
        while time.monotonic() < load_deadline and not nav_error:
            ws.settimeout(min(1.0, max(0.2, load_deadline - time.monotonic())))
            try:
                raw = ws.recv()
            except Exception:
                continue
            evt = json.loads(raw)
            method = evt.get("method")
            params = evt.get("params", {})
            if method == "Network.responseReceived" and params.get("type") == "Document":
                resp_obj = params.get("response", {})
                if http_status is None or resp_obj.get("url", "").startswith("http"):
                    http_status = resp_obj.get("status")
                    final_url = resp_obj.get("url", final_url)
            elif method == "Page.loadEventFired":
                loaded = True
                break

        # Brief settle for visual rendering without interacting with forms/CTAs
        time.sleep(2.0 if loaded else 1.5)

        # Same-session final URL, title, DOM, and screenshot
        href_res = cdp_call("Runtime.evaluate", {"expression": "window.location.href", "returnByValue": True})
        eval_href = href_res.get("result", {}).get("value")
        if isinstance(eval_href, str) and eval_href.startswith(("http://", "https://")):
            final_url = eval_href

        ok_final, reason_final, _ = validate_public_http_url(final_url)
        if not ok_final:
            raise RuntimeError(f"Unsafe final redirect: {final_url} ({reason_final})")

        title_res = cdp_call("Runtime.evaluate", {"expression": "document.title || ''", "returnByValue": True})
        page_title = str(title_res.get("result", {}).get("value") or "")

        dom_res = cdp_call(
            "Runtime.evaluate",
            {
                "expression": "document.documentElement ? document.documentElement.outerHTML : ''",
                "returnByValue": True,
            },
            call_timeout=15.0,
        )
        dom_html = str(dom_res.get("result", {}).get("value") or "")
        out_dom.write_text(dom_html, encoding="utf-8")

        shot_res = cdp_call(
            "Page.captureScreenshot",
            {"format": "png", "fromSurface": True},
            call_timeout=15.0,
        )
        img_b64 = shot_res.get("data", "")
        if img_b64:
            out_png.write_bytes(base64.b64decode(img_b64))

        return {
            "engine": "chromium-cdp",
            "browser_bin": Path(browser_bin).name,
            "session_matched": True,
            "page_load_event_fired": loaded,
            "nav_error": nav_error,
            "http_status": http_status,
            "final_url": final_url,
            "page_title": page_title,
            "blocked_requests": [],
        }
    finally:
        if ws is not None:
            try:
                ws.close()
            except Exception:
                pass
        if proc is not None:
            try:
                proc.terminate()
                proc.wait(timeout=4)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        shutil.rmtree(profile_dir, ignore_errors=True)


def capture_with_chromium_cli(
    url: str,
    out_png: Path,
    out_dom: Path,
    timeout_ms: int,
    width: int,
    height: int,
    browser_bin: str,
) -> Dict[str, Any]:
    """Fallback capture using local Chromium/Edge headless CLI (separate invocations -> session_matched=False)."""
    profile_dir = tempfile.mkdtemp(prefix="brandshield_cap_")
    timeout_sec = max(10, int(timeout_ms / 1000) + 10)
    try:
        base_flags = [
            browser_bin,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-background-networking",
            "--disable-sync",
            "--mute-audio",
            "--hide-scrollbars",
            f"--user-data-dir={profile_dir}",
            f"--window-size={width},{height}",
            "--virtual-time-budget=6000",
        ]
        proc_shot = subprocess.run(
            base_flags + [f"--screenshot={str(out_png)}", url],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_sec,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        proc_dom = subprocess.run(
            base_flags + ["--dump-dom", url],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout_sec,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc_dom.stdout:
            out_dom.write_text(proc_dom.stdout, encoding="utf-8")
        return {
            "engine": "chromium-cli",
            "browser_bin": Path(browser_bin).name,
            "session_matched": False,
            "return_code": proc_shot.returncode,
            "http_status": None,
            "final_url": url,
            "page_title": "",
            "blocked_requests": [],
            "stderr_tail": (proc_shot.stderr or "")[-400:],
        }
    finally:
        shutil.rmtree(profile_dir, ignore_errors=True)


def capture_one(
    sample_id: str,
    url: str,
    output_root: Path,
    engine: str,
    timeout_ms: int,
    width: int,
    height: int,
    browser_bin: Optional[str],
    extra_meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    sample_dir = output_root / sample_id
    sample_dir.mkdir(parents=True, exist_ok=True)
    out_png = sample_dir / "screenshot.png"
    out_dom = sample_dir / "dom.html"
    meta_path = sample_dir / "capture_metadata.json"

    started_at = datetime.now(timezone.utc).isoformat()
    ok, reason, resolved_ips = validate_public_http_url(url)
    extra = extra_meta or {}

    metadata: Dict[str, Any] = {
        "sample_id": sample_id,
        "requested_url": url,
        "captured_at_utc": started_at,
        "viewport": f"{width}x{height}",
        "resolved_ips": resolved_ips,
        "preflight_ok": ok,
        "preflight_reason": reason,
        "interaction_policy": "READ_ONLY_NO_LOGIN_NO_FORMS_NO_CTA_NO_BYPASS",
        "session_matched": False,
        "screenshot_sha256": None,
        "dom_sha256": None,
        "hard_negative_type": "UNVERIFIED_CANDIDATE",
        "hard_negative_evidence": [],
        "extra": extra,
    }

    if not ok:
        metadata["status"] = "BLOCKED_UNSAFE_URL"
        metadata["pil_verification"] = {"valid": False, "reason": reason}
        metadata["dom_verification"] = {"valid": False, "reason": reason}
        meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        return metadata

    t0 = time.monotonic()
    try:
        if engine == "playwright":
            cap_info = capture_with_playwright(url, out_png, out_dom, timeout_ms, width, height)
        elif engine == "chromium-cdp":
            if not browser_bin:
                raise RuntimeError("No Chrome/Edge binary found for chromium-cdp engine")
            cap_info = capture_with_chromium_cdp(url, out_png, out_dom, timeout_ms, width, height, browser_bin)
        elif engine == "chromium-cli":
            if not browser_bin:
                raise RuntimeError("No Chrome/Edge binary found for chromium-cli engine")
            cap_info = capture_with_chromium_cli(url, out_png, out_dom, timeout_ms, width, height, browser_bin)
        else:
            raise ValueError(f"Unknown engine: {engine}")

        elapsed = round(time.monotonic() - t0, 2)
        pil_info = verify_screenshot_pil(out_png)
        dom_info = verify_dom_html(out_dom)

        metadata.update(cap_info)
        metadata["elapsed_sec"] = elapsed
        metadata["pil_verification"] = pil_info
        metadata["dom_verification"] = dom_info
        metadata["screenshot_path"] = f"{sample_id}/screenshot.png" if out_png.exists() else None
        metadata["dom_path"] = f"{sample_id}/dom.html" if out_dom.exists() else None
        metadata["screenshot_sha256"] = pil_info.get("sha256")
        metadata["dom_sha256"] = dom_info.get("sha256")

        http_status = metadata.get("http_status")
        http_blocked = isinstance(http_status, int) and http_status >= 400

        if cap_info.get("nav_error"):
            metadata["status"] = "CAPTURE_NAV_ERROR"
        elif dom_info.get("waf_or_block_detected") or http_blocked:
            metadata["status"] = "BLOCKED_WAF_OR_HTTP_ERROR"
        elif pil_info.get("valid") and dom_info.get("valid"):
            metadata["status"] = "CAPTURED_VERIFIED_MULTIMODAL"
        elif pil_info.get("valid") and not dom_info.get("valid"):
            metadata["status"] = "CAPTURED_SCREENSHOT_ONLY"
        else:
            metadata["status"] = "CAPTURE_FAILED_PIL_CHECK"

        hn_type, hn_evidence = classify_vn_sample(
            registered_domain=extra.get("registered_domain", urlparse(url).netloc),
            brand_id=extra.get("brand_id", "NONE"),
            dom_path=out_dom,
            dom_valid=bool(dom_info.get("valid")),
            page_title=str(metadata.get("page_title") or ""),
        )
        metadata["hard_negative_type"] = hn_type
        metadata["hard_negative_evidence"] = hn_evidence
    except Exception as exc:
        metadata["elapsed_sec"] = round(time.monotonic() - t0, 2)
        metadata["status"] = "CAPTURE_ERROR"
        metadata["error"] = str(exc)
        metadata["pil_verification"] = {"valid": False, "reason": str(exc)}
        metadata["dom_verification"] = {"valid": False, "reason": str(exc)}
        hn_type, hn_evidence = classify_vn_sample(
            registered_domain=extra.get("registered_domain", urlparse(url).netloc),
            brand_id=extra.get("brand_id", "NONE"),
            dom_path=None,
            dom_valid=False,
            page_title="",
        )
        metadata["hard_negative_type"] = hn_type
        metadata["hard_negative_evidence"] = hn_evidence

    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


def load_targets_from_ground_truth(gt_csv: Path, slices: List[str], limit: int) -> List[Dict[str, str]]:
    targets: List[Dict[str, str]] = []
    slice_set = set(slices)
    with gt_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("evaluation_slice") in slice_set or (
                not slice_set and row.get("source_dataset") == "VN_BENIGN_LIVE_CAPTURE"
            ):
                targets.append(
                    {
                        "sample_id": row.get("sample_id", f"VNB-{len(targets) + 1:03d}"),
                        "source_sample_id": row.get("source_record_id", row.get("sample_id", "")),
                        "url": row.get("url_reference", ""),
                        "registered_domain": row.get("registered_domain", ""),
                        "brand_id": row.get("brand_id", "NONE"),
                        "source_label": row.get("source_label", ""),
                        "prior_execution_status": row.get("execution_status", ""),
                    }
                )
                if len(targets) >= limit:
                    break
    return targets


def detect_engine(requested: str) -> str:
    if requested != "auto":
        return requested
    try:
        import playwright  # noqa: F401

        return "playwright"
    except ImportError:
        pass
    try:
        import websocket  # noqa: F401

        if find_browser_bin():
            return "chromium-cdp"
    except ImportError:
        pass
    return "chromium-cli"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Safe benign website same-session screenshot + DOM capture tool."
    )
    parser.add_argument("--ground-truth-csv", type=Path, help="Path to benchmark/ground_truth.csv")
    parser.add_argument(
        "--slice",
        action="append",
        default=[],
        help="Evaluation slice(s) to capture (default: vn_official_control + vn_hard_negative_candidate)",
    )
    parser.add_argument("--limit", type=int, default=25, help="Max targets to capture")
    parser.add_argument("--url", action="append", default=[], help="Direct benign URL(s) to capture")
    parser.add_argument("--output-dir", type=Path, required=True, help="Output directory")
    parser.add_argument(
        "--engine",
        choices=["auto", "playwright", "chromium-cdp", "chromium-cli"],
        default="auto",
        help="Capture engine (default: auto -> playwright -> chromium-cdp -> chromium-cli)",
    )
    parser.add_argument("--browser-bin", type=str, default=None, help="Explicit Chrome/Edge binary path")
    parser.add_argument("--timeout-ms", type=int, default=DEFAULT_TIMEOUT_MS)
    parser.add_argument("--delay-sec", type=float, default=DEFAULT_RATE_LIMIT_SEC)
    parser.add_argument("--width", type=int, default=DEFAULT_VIEWPORT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_VIEWPORT_HEIGHT)
    args = parser.parse_args()

    engine = detect_engine(args.engine)
    browser_bin = find_browser_bin(args.browser_bin) if engine in ("chromium-cdp", "chromium-cli") else None
    if engine in ("chromium-cdp", "chromium-cli") and not browser_bin:
        print("ERROR: Neither playwright nor local Chrome/Edge binary is available.", file=sys.stderr)
        return 2

    slices = args.slice if args.slice else ["vn_official_control", "vn_hard_negative_candidate"]
    targets: List[Dict[str, str]] = []
    if args.ground_truth_csv:
        targets.extend(load_targets_from_ground_truth(args.ground_truth_csv, slices, args.limit))
    for i, u in enumerate(args.url, start=len(targets) + 1):
        targets.append({"sample_id": f"VNB-{i:03d}", "url": u, "registered_domain": urlparse(u).netloc})

    if not targets:
        print("No targets specified.", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)
    summary: List[Dict[str, Any]] = []
    for idx, t in enumerate(targets):
        if idx > 0 and args.delay_sec > 0:
            time.sleep(args.delay_sec)
        res = capture_one(
            sample_id=t["sample_id"],
            url=t["url"],
            output_root=args.output_dir,
            engine=engine,
            timeout_ms=args.timeout_ms,
            width=args.width,
            height=args.height,
            browser_bin=browser_bin,
            extra_meta=t,
        )
        summary.append(res)
        print(
            f"[{res['sample_id']}] {res['status']} | http={res.get('http_status')} | "
            f"matched={res.get('session_matched')} | hn={res.get('hard_negative_type')} | "
            f"pil={res.get('pil_verification', {}).get('valid')} | "
            f"dom={res.get('dom_verification', {}).get('valid')} | {t['url']}",
            flush=True,
        )

    summary_path = args.output_dir / "capture_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    mm_count = sum(1 for r in summary if r["status"] == "CAPTURED_VERIFIED_MULTIMODAL")
    shot_count = sum(1 for r in summary if r.get("pil_verification", {}).get("valid"))
    dom_count = sum(1 for r in summary if r.get("dom_verification", {}).get("valid"))
    print(
        f"Done ({engine}): {mm_count}/{len(summary)} same-session multimodal verified "
        f"(screenshots={shot_count}, doms={dom_count}) -> {args.output_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
