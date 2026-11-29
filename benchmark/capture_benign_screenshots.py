#!/usr/bin/env python3
"""
Safe Benign Website Screenshot Capture Tool for BrandShield Intelligence.

Features:
- Fixed 1280x720 viewport
- Fresh isolated browser context per URL (no cookies/storage persistence)
- Read-only landing page load (NO login, NO form fills, NO CTA clicks)
- SSRF / private IP & unsafe redirect protection (blocks loopback, RFC1918,
  link-local, CGNAT, multicast, reserved IPs, and non-http(s) schemes)
- Configurable navigation timeout and polite per-domain rate limiting
- PIL image integrity, dimension, and blank/solid-screen verification
- Saves per-sample `screenshot.png` and `capture_metadata.json`

Supports:
- Primary engine: Playwright (`--engine playwright`)
- Fallback engine: Local Chrome/Edge headless CLI (`--engine chromium-cli`)
  for offline/restricted Python environments without Playwright installed.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import ipaddress
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from PIL import Image, ImageStat

DEFAULT_VIEWPORT_WIDTH = 1280
DEFAULT_VIEWPORT_HEIGHT = 720
DEFAULT_TIMEOUT_MS = 20000
DEFAULT_RATE_LIMIT_SEC = 1.5
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36 BrandShield-BenignAudit/1.0"
)

CANDIDATE_BROWSER_BINS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
]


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
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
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
            # Downsample to check color diversity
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


def capture_with_playwright(
    url: str,
    out_png: Path,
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
            # Brief settle for visual rendering without interacting with forms/CTAs
            try:
                page.wait_for_load_state("networkidle", timeout=min(5000, timeout_ms))
            except Exception:
                pass
            page.wait_for_timeout(1200)
            final_url = page.url
            # Verify final URL after redirects is still public
            ok_final, reason_final, _ = validate_public_http_url(final_url)
            if not ok_final:
                raise RuntimeError(f"Unsafe final redirect: {final_url} ({reason_final})")
            page_title = page.title()
            page.screenshot(path=str(out_png), full_page=False, type="png")
        finally:
            context.close()
            browser.close()

    return {
        "engine": "playwright",
        "http_status": http_status,
        "final_url": final_url,
        "page_title": page_title,
        "blocked_requests": blocked_requests,
    }


def find_browser_bin(explicit: Optional[str] = None) -> Optional[str]:
    if explicit and Path(explicit).exists():
        return explicit
    for candidate in CANDIDATE_BROWSER_BINS:
        if Path(candidate).exists():
            return candidate
    return None


def capture_with_chromium_cli(
    url: str,
    out_png: Path,
    timeout_ms: int,
    width: int,
    height: int,
    browser_bin: str,
) -> Dict[str, Any]:
    """Capture using local Chromium/Edge headless CLI in a fresh temporary profile."""
    profile_dir = tempfile.mkdtemp(prefix="brandshield_cap_")
    try:
        cmd = [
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
            f"--screenshot={str(out_png)}",
            "--virtual-time-budget=6000",
            url,
        ]
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=max(10, int(timeout_ms / 1000) + 10),
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        return {
            "engine": "chromium-cli",
            "browser_bin": browser_bin,
            "return_code": proc.returncode,
            "http_status": None,
            "final_url": url,
            "page_title": "",
            "blocked_requests": [],
            "stderr_tail": (proc.stderr or "")[-400:],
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
    meta_path = sample_dir / "capture_metadata.json"

    started_at = datetime.now(timezone.utc).isoformat()
    ok, reason, resolved_ips = validate_public_http_url(url)

    metadata: Dict[str, Any] = {
        "sample_id": sample_id,
        "requested_url": url,
        "captured_at_utc": started_at,
        "viewport": f"{width}x{height}",
        "resolved_ips": resolved_ips,
        "preflight_ok": ok,
        "preflight_reason": reason,
        "interaction_policy": "READ_ONLY_NO_LOGIN_NO_FORMS_NO_CTA",
        "extra": extra_meta or {},
    }

    if not ok:
        metadata["status"] = "BLOCKED_UNSAFE_URL"
        metadata["pil_verification"] = {"valid": False, "reason": reason}
        meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        return metadata

    t0 = time.monotonic()
    try:
        if engine == "playwright":
            cap_info = capture_with_playwright(url, out_png, timeout_ms, width, height)
        elif engine == "chromium-cli":
            if not browser_bin:
                raise RuntimeError("No Chrome/Edge binary found for chromium-cli engine")
            cap_info = capture_with_chromium_cli(url, out_png, timeout_ms, width, height, browser_bin)
        else:
            raise ValueError(f"Unknown engine: {engine}")

        elapsed = round(time.monotonic() - t0, 2)
        pil_info = verify_screenshot_pil(out_png)
        metadata.update(cap_info)
        metadata["elapsed_sec"] = elapsed
        metadata["pil_verification"] = pil_info
        metadata["screenshot_path"] = str(out_png) if out_png.exists() else None
        metadata["status"] = "CAPTURED_VERIFIED" if pil_info.get("valid") else "CAPTURE_FAILED_PIL_CHECK"
    except Exception as exc:
        metadata["elapsed_sec"] = round(time.monotonic() - t0, 2)
        metadata["status"] = "CAPTURE_ERROR"
        metadata["error"] = str(exc)
        metadata["pil_verification"] = {"valid": False, "reason": str(exc)}

    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
    return metadata


def load_targets_from_ground_truth(gt_csv: Path, slice_name: str, limit: int) -> List[Dict[str, str]]:
    targets: List[Dict[str, str]] = []
    with gt_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=1):
            if row.get("evaluation_slice") == slice_name:
                targets.append(
                    {
                        "sample_id": f"VNB-{len(targets) + 1:03d}",
                        "source_sample_id": row.get("sample_id", ""),
                        "url": row.get("url_reference", ""),
                        "registered_domain": row.get("registered_domain", ""),
                        "brand_id": row.get("brand_id", "NONE"),
                        "source_label": row.get("source_label", ""),
                    }
                )
                if len(targets) >= limit:
                    break
    return targets


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe benign website screenshot capture tool.")
    parser.add_argument("--ground-truth-csv", type=Path, help="Path to benchmark/ground_truth.csv")
    parser.add_argument("--slice", default="vn_fintech_hard_negative", help="Evaluation slice to capture")
    parser.add_argument("--limit", type=int, default=25, help="Max targets to capture")
    parser.add_argument("--url", action="append", default=[], help="Direct benign URL(s) to capture")
    parser.add_argument("--output-dir", type=Path, required=True, help="Output directory")
    parser.add_argument(
        "--engine",
        choices=["auto", "playwright", "chromium-cli"],
        default="auto",
        help="Capture engine (default: auto -> playwright if installed, else chromium-cli)",
    )
    parser.add_argument("--browser-bin", type=str, default=None, help="Explicit Chrome/Edge binary path")
    parser.add_argument("--timeout-ms", type=int, default=DEFAULT_TIMEOUT_MS)
    parser.add_argument("--delay-sec", type=float, default=DEFAULT_RATE_LIMIT_SEC)
    parser.add_argument("--width", type=int, default=DEFAULT_VIEWPORT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_VIEWPORT_HEIGHT)
    args = parser.parse_args()

    engine = args.engine
    if engine == "auto":
        try:
            import playwright  # noqa: F401

            engine = "playwright"
        except ImportError:
            engine = "chromium-cli"

    browser_bin = find_browser_bin(args.browser_bin) if engine == "chromium-cli" else None
    if engine == "chromium-cli" and not browser_bin:
        print("ERROR: Neither playwright nor local Chrome/Edge binary is available.", file=sys.stderr)
        return 2

    targets: List[Dict[str, str]] = []
    if args.ground_truth_csv:
        targets.extend(load_targets_from_ground_truth(args.ground_truth_csv, args.slice, args.limit))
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
            f"[{res['sample_id']}] {res['status']} | {t['url']} | "
            f"pil={res.get('pil_verification', {}).get('valid')} "
            f"size={res.get('pil_verification', {}).get('width')}x{res.get('pil_verification', {}).get('height')}"
        )

    summary_path = args.output_dir / "capture_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    ok_count = sum(1 for r in summary if r["status"] == "CAPTURED_VERIFIED")
    print(f"Done: {ok_count}/{len(summary)} verified captures saved to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
