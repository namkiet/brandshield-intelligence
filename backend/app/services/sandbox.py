from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urljoin, urlsplit, urlunsplit

import httpx

from playwright.async_api import (
    Browser,
    BrowserContext,
    Error as PlaywrightError,
    Playwright,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)

from ..config import Settings
from .tls_probe import probe_tls
from .url_guard import GuardError, ParsedTarget, UrlGuard

logger = logging.getLogger(__name__)

DOM_SCRIPT = (Path(__file__).with_name("dom_extract.js")).read_text(encoding="utf-8")

# Runs in the page after DOMContentLoaded. Waits until visible skeleton/loading
# indicators are gone and body text/image counts have been stable for a short
# window, or until the per-scan budget is exhausted. Returns a small report.
SETTLE_SCRIPT = r"""
(args) => {
  const minMs = args.minMs;
  const stableMs = args.stableMs;
  const maxMs = args.maxMs;
  const noSkeletonMaxMs = args.noSkeletonMaxMs;
  const vw = window.innerWidth || 1280;
  const vh = window.innerHeight || 720;
  const now = performance.now();

  const classOf = (el) => {
    const value = el.className;
    if (typeof value === "string") return value;
    return el.getAttribute("class") || "";
  };
  const inViewport = (el) => {
    const rect = el.getBoundingClientRect();
    if (rect.width <= 1 || rect.height <= 1) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") {
      return false;
    }
    return rect.right > 0 && rect.bottom > 0 && rect.left < vw && rect.top < vh;
  };
  const countBusy = () => {
    const selectors = [
      '[class*="skeleton" i]',
      '[class*="shimmer" i]',
      '[aria-busy="true"]',
      'tp-yt-paper-spinner',
      '[data-loading="true"]'
    ];
    const seen = new Set();
    let count = 0;
    for (const selector of selectors) {
      for (const el of document.querySelectorAll(selector)) {
        if (seen.has(el)) continue;
        seen.add(el);
        const cls = classOf(el);
        if (/hide-skeleton|skeleton-hidden/i.test(cls)) continue;
        if (inViewport(el)) count += 1;
      }
    }
    return count;
  };

  if (!window.__bsSettle) {
    window.__bsSettle = {
      first: now,
      lastChange: now,
      text: -1,
      images: -1,
      initialSkeletons: countBusy()
    };
  }
  const state = window.__bsSettle;
  const text = (document.body && document.body.innerText ? document.body.innerText : "").length;
  const images = document.images.length;
  if (Math.abs(text - state.text) > 10 || images !== state.images) {
    state.text = text;
    state.images = images;
    state.lastChange = now;
  }
  const busy = countBusy();
  const elapsed = now - state.first;
  const stableFor = now - state.lastChange;
  const ready = document.readyState === "complete";
  const limit = state.initialSkeletons > 0 || busy > 0 ? maxMs : noSkeletonMaxMs;
  const settled = elapsed >= minMs && ready && busy === 0 && stableFor >= stableMs;
  if (!settled && elapsed < limit) return false;
  return {
    reason: settled ? "settled" : "max",
    waited_ms: Math.round(elapsed),
    visible_skeletons: busy,
    initial_skeletons: state.initialSkeletons,
    text_length: text,
    images: images,
    stable_ms: Math.round(stableFor),
    limit_ms: Math.round(limit)
  };
}
"""

COUNT_BUSY_SCRIPT = r"""
() => {
  const vw = window.innerWidth || 1280;
  const vh = window.innerHeight || 720;
  const visible = (el) => {
    const rect = el.getBoundingClientRect();
    if (rect.width <= 1 || rect.height <= 1) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || style.opacity === "0") {
      return false;
    }
    return rect.right > 0 && rect.bottom > 0 && rect.left < vw && rect.top < vh;
  };
  let count = 0;
  const seen = new Set();
  for (const el of document.querySelectorAll(
    '[class*="skeleton" i], [class*="shimmer" i], [aria-busy="true"], tp-yt-paper-spinner, [data-loading="true"]'
  )) {
    if (seen.has(el)) continue;
    seen.add(el);
    const value = el.className;
    const cls = typeof value === "string" ? value : (el.getAttribute("class") || "");
    if (/hide-skeleton|skeleton-hidden/i.test(cls)) continue;
    if (visible(el)) count += 1;
  }
  return {
    visible_skeletons: count,
    text_length: (document.body && document.body.innerText ? document.body.innerText : "").length,
    images: document.images.length
  };
}
"""

_BLOCKED_RESOURCE_TYPES = {"media", "websocket"}
_BLOCKED_EXTENSIONS = {
    ".exe",
    ".msi",
    ".bat",
    ".cmd",
    ".scr",
    ".ps1",
    ".vbs",
    ".jar",
    ".apk",
    ".dmg",
    ".pkg",
    ".deb",
    ".rpm",
    ".iso",
    ".img",
    ".bin",
    ".zip",
    ".rar",
    ".7z",
    ".tar",
    ".gz",
    ".bz2",
    ".xz",
    ".mp4",
    ".avi",
    ".mkv",
    ".mov",
    ".wmv",
    ".flv",
    ".webm",
    ".mp3",
    ".wav",
    ".flac",
    ".m4a",
}
_LAUNCH_ARGS = [
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--disable-extensions",
    "--disable-background-networking",
    "--no-first-run",
    "--no-default-browser-check",
    "--mute-audio",
]
if os.name != "nt":
    _LAUNCH_ARGS.append("--no-sandbox")


def _build_pinned_request_args(
    url: str,
    pinned_ip: str,
    headers: dict[str, str] | None = None,
) -> tuple[str, dict[str, str], dict[str, str]]:
    """Rewrite a validated URL to connect directly to `pinned_ip` while preserving Host & SNI."""
    parts = urlsplit(url)
    host_lit = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
    pinned_netloc = f"{host_lit}:{parts.port}" if parts.port is not None else host_lit
    pinned_url = urlunsplit((parts.scheme, pinned_netloc, parts.path or "/", parts.query, ""))
    clean_headers = {
        k: v
        for k, v in (headers or {}).items()
        if k.lower() not in {"host", "content-length", "connection"}
    }
    clean_headers["Host"] = parts.netloc
    extensions = (
        {"sni_hostname": parts.hostname}
        if parts.scheme == "https" and parts.hostname
        else {}
    )
    return pinned_url, clean_headers, extensions


_STRIP_FULFILL_HEADERS = frozenset({"content-encoding", "content-length", "transfer-encoding"})


def _first_line(exc: BaseException) -> str:
    lines = str(exc).strip().splitlines()
    return (lines[0] if lines else type(exc).__name__)[:300]


class SandboxError(RuntimeError):
    def __init__(self, code: str, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail


@dataclass
class SandboxCapture:
    requested_url: str
    final_url: str
    status_code: int | None
    screenshot_png: bytes
    screenshot_sha256: str
    html: str
    html_sha256: str
    dom: dict
    redirect_chain: list[dict]
    tls: dict | None
    blocked_requests: list[dict]
    blocked_request_count: int
    page_errors: list[str]
    warnings: list[str]
    partial: bool
    settle: dict
    timings: dict[str, float] = field(default_factory=dict)
    dialogs: list[dict] = field(default_factory=list)
    opened_pages: list[dict] = field(default_factory=list)


class BrowserManager:
    """One browser process, one fresh context per scan, max N concurrent scans."""

    def __init__(self, settings: Settings, guard: UrlGuard) -> None:
        self.settings = settings
        self.guard = guard
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._channel: str | None = None
        self._start_error: str | None = None
        self._start_lock = asyncio.Lock()
        self._slots = asyncio.Semaphore(settings.max_concurrent_scans)

    @property
    def ready(self) -> bool:
        return self._browser is not None and self._browser.is_connected()

    @property
    def channel(self) -> str | None:
        return self._channel

    @property
    def start_error(self) -> str | None:
        return self._start_error

    async def start(self) -> None:
        async with self._start_lock:
            if self.ready:
                return
            self._start_error = None
            if self._playwright is None:
                self._playwright = await async_playwright().start()

            attempts: list[tuple[str, dict]] = [
                ("bundled", {}),
                ("msedge", {"channel": "msedge"}),
                ("chrome", {"channel": "chrome"}),
            ]
            errors: list[str] = []
            for name, kwargs in attempts:
                try:
                    self._browser = await self._playwright.chromium.launch(
                        headless=True,
                        args=_LAUNCH_ARGS,
                        **kwargs,
                    )
                    self._channel = name
                    logger.info("Sandbox browser ready (channel=%s, version=%s)", name, self._browser.version)
                    return
                except Exception as exc:  # noqa: BLE001 - try next installed browser
                    errors.append(f"{name}: {_first_line(exc)}")

            self._start_error = " | ".join(errors)
            await self._playwright.stop()
            self._playwright = None
            raise SandboxError(
                "BROWSER_UNAVAILABLE",
                "Không khởi động được Chromium/Edge/Chrome headless.",
                self._start_error,
            )

    async def stop(self) -> None:
        if self._browser is not None:
            try:
                await self._browser.close()
            except Exception:  # noqa: BLE001
                pass
            self._browser = None
        if self._playwright is not None:
            try:
                await self._playwright.stop()
            except Exception:  # noqa: BLE001
                pass
            self._playwright = None

    async def capture(self, target: ParsedTarget) -> SandboxCapture:
        if not self.ready:
            try:
                await self.start()
            except SandboxError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise SandboxError(
                    "BROWSER_UNAVAILABLE",
                    "Không khởi động được sandbox browser.",
                    _first_line(exc),
                ) from exc

        try:
            await asyncio.wait_for(self._slots.acquire(), timeout=10)
        except asyncio.TimeoutError as exc:
            raise SandboxError(
                "SANDBOX_BUSY",
                "Hệ thống quét đang bận, vui lòng thử lại sau ít giây.",
            ) from exc

        try:
            return await asyncio.wait_for(
                self._capture_locked(target),
                timeout=self.settings.scan_timeout_s,
            )
        except asyncio.TimeoutError as exc:
            raise SandboxError(
                "SCAN_TIMEOUT",
                f"Quét vượt quá {self.settings.scan_timeout_s}s.",
            ) from exc
        finally:
            self._slots.release()

    async def _capture_locked(self, target: ParsedTarget) -> SandboxCapture:
        assert self._browser is not None
        started = time.perf_counter()
        timings: dict[str, float] = {}

        context: BrowserContext = await self._browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=1,
            ignore_https_errors=True,
            java_script_enabled=True,
            accept_downloads=False,
            service_workers="block",
            locale="vi-VN",
            timezone_id="Asia/Ho_Chi_Minh",
            user_agent=self.settings.user_agent,
            extra_http_headers={
                "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            },
        )

        blocked_requests: list[dict] = []
        blocked_count = 0
        budget_blocked_count = 0
        policy_blocked_count = 0
        route_error_count = 0
        page_errors: list[str] = []
        doc_responses: list[dict] = []
        dialogs: list[dict] = []
        opened_pages: list[dict] = []
        popup_tasks: list[asyncio.Task] = []
        dns_cache: dict[tuple[str, int], tuple[str, ...]] = {}
        dns_lock = asyncio.Lock()
        pinned_client = httpx.AsyncClient(verify=False, follow_redirects=False, timeout=5.0)
        request_count = 0
        page = None
        _MAX_REDIRECT_HOPS = 5

        async def _validate_url(raw_target: str) -> tuple[ParsedTarget, tuple[str, ...]]:
            parsed_target = self.guard.inspect_request(raw_target)
            key = (parsed_target.host_ascii, parsed_target.port)
            async with dns_lock:
                cached_ips = dns_cache.get(key)
            if cached_ips is None:
                checked_target = await asyncio.wait_for(
                    asyncio.to_thread(self.guard.validate_target, parsed_target),
                    timeout=5,
                )
                cached_ips = checked_target.resolved_ips
                async with dns_lock:
                    dns_cache[key] = cached_ips
            return parsed_target, cached_ips

        async def _pinned_fetch(
            url: str,
            *,
            method: str = "GET",
            headers: dict[str, str] | None = None,
            body: bytes | None = None,
            pinned_ip: str,
        ) -> httpx.Response:
            pinned_url, clean_headers, extensions = _build_pinned_request_args(
                url, pinned_ip, headers
            )
            return await pinned_client.request(
                method,
                pinned_url,
                headers=clean_headers,
                content=body,
                extensions=extensions,
            )

        async def handle_route(route, request) -> None:  # type: ignore[no-untyped-def]
            nonlocal request_count, blocked_count, budget_blocked_count
            nonlocal policy_blocked_count, route_error_count
            blocked_url = request.url
            try:
                url = request.url
                if url.startswith(("data:", "blob:", "about:")):
                    await route.continue_()
                    return

                if request.resource_type in _BLOCKED_RESOURCE_TYPES:
                    await route.abort("blockedbyclient")
                    return

                path = urlsplit(url).path.lower()
                if any(path.endswith(ext) for ext in _BLOCKED_EXTENSIONS):
                    await route.abort("blockedbyclient")
                    return

                request_count += 1
                if request_count > self.settings.max_requests_per_scan:
                    blocked_count += 1
                    budget_blocked_count += 1
                    if blocked_count <= 25:
                        blocked_requests.append(
                            {
                                "url": request.url[:500],
                                "code": "REQUEST_BUDGET_EXCEEDED",
                                "message": f"Vượt quá {self.settings.max_requests_per_scan} request.",
                            }
                        )
                    await route.abort("blockedbyclient")
                    return

                parsed_req, ips = await _validate_url(url)

                # Fetch with max_redirects=0 against the validated pinned IP and follow up to
                # _MAX_REDIRECT_HOPS manually, validating every hop before connecting.
                current_url = url
                req_headers = await request.all_headers()
                fetched = await _pinned_fetch(
                    url,
                    method=request.method,
                    headers=req_headers,
                    body=request.post_data_buffer,
                    pinned_ip=parsed_req.host_ascii if parsed_req.is_ip_literal else ips[0],
                )
                hops = 0
                while 300 <= fetched.status_code < 400 and hops < _MAX_REDIRECT_HOPS:
                    loc_header = fetched.headers.get("location")
                    if not loc_header:
                        break
                    next_url = urljoin(current_url, loc_header)
                    blocked_url = next_url
                    parsed_next, next_ips = await _validate_url(next_url)
                    next_method = "GET" if fetched.status_code in (301, 302, 303) else request.method
                    fetched = await _pinned_fetch(
                        next_url,
                        method=next_method,
                        headers={"User-Agent": self.settings.user_agent},
                        pinned_ip=parsed_next.host_ascii if parsed_next.is_ip_literal else next_ips[0],
                    )
                    current_url = next_url
                    hops += 1

                if 300 <= fetched.status_code < 400 and fetched.headers.get("location"):
                    raise GuardError(
                        "TOO_MANY_REDIRECTS",
                        f"Vượt quá {_MAX_REDIRECT_HOPS} bước chuyển hướng trong sandbox.",
                    )

                fulfill_headers = {
                    k: v
                    for k, v in fetched.headers.items()
                    if k.lower() not in _STRIP_FULFILL_HEADERS
                }
                await route.fulfill(
                    status=fetched.status_code,
                    headers=fulfill_headers,
                    body=fetched.content,
                )
            except GuardError as exc:
                blocked_count += 1
                policy_blocked_count += 1
                if blocked_count <= 25:
                    blocked_requests.append(
                        {
                            "url": blocked_url[:500],
                            "code": exc.code,
                            "message": exc.message,
                        }
                    )
                try:
                    await route.abort("blockedbyclient")
                except PlaywrightError:
                    pass
            except Exception as exc:  # noqa: BLE001 - never let route errors hang a request
                blocked_count += 1
                route_error_count += 1
                if blocked_count <= 25:
                    blocked_requests.append(
                        {
                            "url": blocked_url[:500],
                            "code": "ROUTE_ERROR",
                            "message": _first_line(exc),
                        }
                    )
                try:
                    await route.abort("blockedbyclient")
                except PlaywrightError:
                    pass

        tls_task: asyncio.Task | None = None
        try:
            await context.route("**/*", handle_route)
            page = await context.new_page()
            page.set_default_timeout(self.settings.nav_timeout_ms)

            async def _capture_popup(new_page) -> None:  # type: ignore[no-untyped-def]
                try:
                    await new_page.wait_for_load_state("domcontentloaded", timeout=1500)
                except Exception:  # noqa: BLE001
                    pass
                try:
                    url = str(new_page.url or "")
                    title = ""
                    try:
                        title = str(await new_page.title() or "")[:200]
                    except Exception:  # noqa: BLE001
                        pass
                    if len(opened_pages) < 5 and url:
                        opened_pages.append({"url": url[:500], "title": title})
                finally:
                    try:
                        await new_page.close()
                    except PlaywrightError:
                        pass

            def on_new_page(new_page) -> None:  # type: ignore[no-untyped-def]
                if new_page != page and len(popup_tasks) < 5:
                    popup_tasks.append(asyncio.create_task(_capture_popup(new_page)))

            def on_dialog(dialog) -> None:  # type: ignore[no-untyped-def]
                if len(dialogs) < 5:
                    dialogs.append(
                        {
                            "type": str(dialog.type or "alert"),
                            "message": str(dialog.message or "")[:300],
                        }
                    )
                asyncio.create_task(dialog.dismiss())

            context.on("page", on_new_page)
            page.on("dialog", on_dialog)

            redirect_locations: list[str] = []

            def on_response(response) -> None:  # type: ignore[no-untyped-def]
                try:
                    if response.request.resource_type != "document":
                        return
                    if response.frame != page.main_frame:
                        return
                    doc_responses.append({"url": response.url, "status": response.status})
                    if 300 <= int(response.status) < 400:
                        loc = response.headers.get("location")
                        if loc:
                            redirect_locations.append(urljoin(response.url, loc))
                except Exception:  # noqa: BLE001
                    pass

            def on_page_error(error) -> None:  # type: ignore[no-untyped-def]
                if len(page_errors) < 10:
                    page_errors.append(str(error)[:300])

            page.on("response", on_response)
            page.on("pageerror", on_page_error)

            nav_started = time.perf_counter()
            status_code: int | None = None
            nav_error: str | None = None

            # Pre-resolve main-document 3xx redirects hop-by-hop with UrlGuard
            # before page.goto so Chromium lands on the real final URL and never
            # follows an unvalidated redirect hop.
            nav_url = target.normalized_url
            pre_hops = 0
            try:
                parsed_nav, nav_ips = await _validate_url(nav_url)
                while pre_hops < _MAX_REDIRECT_HOPS:
                    pre_resp = await _pinned_fetch(
                        nav_url,
                        headers={"User-Agent": self.settings.user_agent},
                        pinned_ip=parsed_nav.host_ascii if parsed_nav.is_ip_literal else nav_ips[0],
                    )
                    if 300 <= pre_resp.status_code < 400 and pre_resp.headers.get("location"):
                        doc_responses.append({"url": nav_url, "status": pre_resp.status_code})
                        next_nav_url = urljoin(nav_url, pre_resp.headers["location"])
                        parsed_nav, nav_ips = await _validate_url(next_nav_url)
                        nav_url = next_nav_url
                        pre_hops += 1
                    else:
                        break
                else:
                    raise GuardError(
                        "TOO_MANY_REDIRECTS",
                        f"Vượt quá {_MAX_REDIRECT_HOPS} bước chuyển hướng trong sandbox.",
                    )
            except TimeoutError as exc:
                raise SandboxError(
                    "REQUEST_BLOCKED",
                    "Tra cứu DNS quá thời gian cho đích chuyển hướng trong sandbox.",
                    str(exc),
                ) from exc
            except GuardError as exc:
                policy_blocked_count += 1
                blocked_requests.append(
                    {
                        "url": nav_url[:500],
                        "code": exc.code,
                        "message": exc.message,
                    }
                )
                raise SandboxError(
                    "REQUEST_BLOCKED",
                    "Trang chuyển hướng tới đích bị chặn bởi SSRF guard trong sandbox.",
                    exc.message,
                ) from exc
            except Exception:  # noqa: BLE001 - let page.goto report normal navigation errors
                pass

            try:
                response = await page.goto(
                    nav_url,
                    wait_until="domcontentloaded",
                    timeout=self.settings.nav_timeout_ms,
                )
                if response is not None:
                    status_code = response.status
            except PlaywrightTimeoutError:
                nav_error = f"NAVIGATION_TIMEOUT sau {self.settings.nav_timeout_ms}ms"
            except PlaywrightError as exc:
                nav_error = f"NAVIGATION_FAILED: {_first_line(exc)}"
            timings["navigation_ms"] = round((time.perf_counter() - nav_started) * 1000, 1)

            for loc_url in redirect_locations:
                try:
                    parsed_loc = self.guard.inspect_request(loc_url)
                    await asyncio.wait_for(
                        asyncio.to_thread(self.guard.validate_target, parsed_loc),
                        timeout=5,
                    )
                except TimeoutError as exc:
                    raise SandboxError(
                        "REQUEST_BLOCKED",
                        "Tra cứu DNS quá thời gian cho đích chuyển hướng trong sandbox.",
                        str(exc),
                    ) from exc
                except GuardError as exc:
                    policy_blocked_count += 1
                    blocked_requests.append(
                        {
                            "url": loc_url[:500],
                            "code": exc.code,
                            "message": exc.message,
                        }
                    )
                    raise SandboxError(
                        "REQUEST_BLOCKED",
                        "Trang chuyển hướng tới đích bị chặn bởi SSRF guard trong sandbox.",
                        exc.message,
                    ) from exc

            is_error_page = page.url in {"about:blank", ""} or page.url.startswith("chrome-error://")
            if (nav_error and is_error_page) or (is_error_page and policy_blocked_count > 0):
                if policy_blocked_count > 0:
                    policy_entry = next(
                        (
                            item
                            for item in blocked_requests
                            if str(item.get("code", "")).startswith(("BLOCKED_", "DNS_FAILURE"))
                        ),
                        blocked_requests[0] if blocked_requests else {},
                    )
                    raise SandboxError(
                        "REQUEST_BLOCKED",
                        "Trang bị chặn bởi SSRF guard trong sandbox.",
                        policy_entry.get("message"),
                    )
                raise SandboxError("NAVIGATION_FAILED", nav_error or "Trang chuyển hướng tới trang lỗi trình duyệt.")

            settle_started = time.perf_counter()
            settle: dict = {
                "reason": "navigation_error" if nav_error else "skipped",
                "waited_ms": 0.0,
                "budget_ms": 0,
                "visible_skeletons": None,
                "initial_skeletons": None,
                "text_length": None,
                "images": None,
                "stable_ms": None,
            }
            if not nav_error:
                nav_elapsed_ms = float(timings.get("navigation_ms", 0.0))
                budget = int(
                    min(
                        self.settings.settle_timeout_ms,
                        max(0, self.settings.capture_budget_ms - nav_elapsed_ms),
                    )
                )
                settle["budget_ms"] = budget
                if budget >= 150:
                    try:
                        handle = await page.wait_for_function(
                            SETTLE_SCRIPT,
                            arg={
                                "minMs": 400,
                                "stableMs": 500,
                                "maxMs": budget,
                                "noSkeletonMaxMs": min(
                                    self.settings.settle_no_skeleton_timeout_ms,
                                    budget,
                                ),
                            },
                            polling=200,
                            timeout=budget + 600,
                        )
                        settle.update(await handle.json_value())
                    except PlaywrightTimeoutError:
                        settle["reason"] = "timeout"
                    except Exception as exc:  # noqa: BLE001 - settle must not kill the scan
                        settle["reason"] = "error"
                        settle["error"] = _first_line(exc)

                    settle["waited_ms"] = round(
                        (time.perf_counter() - settle_started) * 1000, 1
                    )
                    if settle.get("reason") in {"timeout", "error"}:
                        try:
                            final_state = await asyncio.wait_for(
                                page.evaluate(COUNT_BUSY_SCRIPT), timeout=1
                            )
                            settle.update(final_state)
                        except Exception:  # noqa: BLE001
                            pass
                else:
                    settle["reason"] = "budget_exhausted"
            timings["settle_ms"] = round(
                (time.perf_counter() - settle_started) * 1000, 1
            )

            # Settle already required 500 ms of stable content, so no extra paint
            # delay is needed. Keep a short grace period only for failed navigation.
            if nav_error:
                try:
                    await page.wait_for_timeout(100)
                except PlaywrightError:
                    pass

            final_url = page.url or target.normalized_url
            if final_url.startswith("chrome-error://") or (
                final_url in {"about:blank", ""} and policy_blocked_count > 0
            ):
                if policy_blocked_count > 0:
                    policy_entry = next(
                        (
                            item
                            for item in blocked_requests
                            if str(item.get("code", "")).startswith(("BLOCKED_", "DNS_FAILURE"))
                        ),
                        blocked_requests[0] if blocked_requests else {},
                    )
                    raise SandboxError(
                        "REQUEST_BLOCKED",
                        "Trang chuyển hướng tới đích bị chặn bởi SSRF guard trong sandbox.",
                        policy_entry.get("message"),
                    )
                raise SandboxError(
                    "NAVIGATION_FAILED",
                    "Trang chuyển hướng tới trang lỗi trình duyệt.",
                )

            # TLS is independent of the page; overlap it with screenshot/DOM work.
            tls: dict | None = None
            if final_url.startswith("https://"):
                async def _probe_tls_timed(url: str) -> tuple[dict, float]:
                    probe_started = time.perf_counter()
                    try:
                        parsed_tls, ips = await _validate_url(url)
                        pin = parsed_tls.host_ascii if parsed_tls.is_ip_literal else (ips[0] if ips else None)
                        result = await asyncio.to_thread(probe_tls, url, pinned_ip=pin)
                    except Exception as exc:  # noqa: BLE001
                        result = {"error": _first_line(exc)}
                    return result, round((time.perf_counter() - probe_started) * 1000, 1)

                tls_task = asyncio.create_task(_probe_tls_timed(final_url))

            shot_started = time.perf_counter()
            try:
                screenshot_png = await page.screenshot(
                    type="png",
                    full_page=False,
                    animations="disabled",
                    caret="hide",
                    timeout=self.settings.screenshot_timeout_ms,
                )
            except PlaywrightError as exc:
                raise SandboxError(
                    "SCREENSHOT_FAILED",
                    "Không chụp được ảnh giao diện trang.",
                    _first_line(exc),
                ) from exc
            timings["screenshot_ms"] = round((time.perf_counter() - shot_started) * 1000, 1)

            dom_started = time.perf_counter()
            dom: dict = {}
            dom_error: str | None = None
            try:
                dom = await asyncio.wait_for(page.evaluate(DOM_SCRIPT), timeout=5)
            except Exception as exc:  # noqa: BLE001
                dom_error = _first_line(exc)
            timings["dom_ms"] = round((time.perf_counter() - dom_started) * 1000, 1)

            html = ""
            html_error: str | None = None
            try:
                html = await asyncio.wait_for(page.content(), timeout=5)
                if len(html) > self.settings.max_html_bytes:
                    html = html[: self.settings.max_html_bytes]
            except Exception as exc:  # noqa: BLE001
                html_error = _first_line(exc)

            tls_await_started = time.perf_counter()
            if tls_task is not None:
                try:
                    tls, tls_ms = await asyncio.wait_for(tls_task, timeout=6)
                    timings["tls_ms"] = tls_ms
                except Exception as exc:  # noqa: BLE001
                    tls = {"error": _first_line(exc)}
                    timings["tls_ms"] = round(
                        (time.perf_counter() - tls_await_started) * 1000, 1
                    )
            else:
                timings["tls_ms"] = 0.0

            if not dom.get("title"):
                try:
                    dom["title"] = await page.title()
                except PlaywrightError:
                    dom["title"] = ""

            chain = _dedupe_chain(doc_responses)
            if not chain:
                chain = [{"url": final_url, "status": status_code}]
            if target.normalized_url not in {item["url"] for item in chain}:
                chain.insert(0, {"url": target.normalized_url, "status": None})

            warnings: list[str] = []
            if nav_error:
                warnings.append(nav_error)
            if settle.get("reason") == "max" and (settle.get("visible_skeletons") or 0) > 0:
                warnings.append(
                    "Page may still be loading: "
                    f"{settle['visible_skeletons']} skeleton/loading indicator(s) visible at capture."
                )
            elif settle.get("reason") in {"timeout", "error"}:
                warnings.append(
                    f"Page settle wait ended with {settle['reason']}; capture may be incomplete."
                )
            elif settle.get("reason") == "budget_exhausted":
                warnings.append(
                    "Capture budget exhausted before the page settled; capture may be incomplete."
                )
            if dom_error:
                warnings.append(f"DOM extraction failed: {dom_error}")
            if html_error:
                warnings.append(f"HTML capture failed: {html_error}")
            if isinstance(tls, dict) and tls.get("error"):
                warnings.append(f"TLS probe failed: {tls['error']}")
            if policy_blocked_count:
                warnings.append(
                    f"{policy_blocked_count} request(s) blocked by SSRF policy."
                )
            if route_error_count:
                warnings.append(
                    f"{route_error_count} request(s) failed sandbox validation."
                )
            if budget_blocked_count:
                warnings.append(
                    f"{budget_blocked_count} request(s) skipped after the "
                    f"{self.settings.max_requests_per_scan}-request budget."
                )

            screenshot_sha256 = hashlib.sha256(screenshot_png).hexdigest()
            html_sha256 = hashlib.sha256(html.encode("utf-8")).hexdigest()
            timings["sandbox_ms"] = round((time.perf_counter() - started) * 1000, 1)

            if popup_tasks:
                await asyncio.gather(*popup_tasks, return_exceptions=True)

            return SandboxCapture(
                requested_url=target.normalized_url,
                final_url=final_url,
                status_code=status_code,
                screenshot_png=screenshot_png,
                screenshot_sha256=screenshot_sha256,
                html=html,
                html_sha256=html_sha256,
                dom=dom,
                redirect_chain=chain,
                tls=tls,
                blocked_requests=blocked_requests,
                blocked_request_count=blocked_count,
                page_errors=page_errors,
                warnings=warnings,
                partial=bool(nav_error),
                settle=settle,
                timings=timings,
                dialogs=dialogs,
                opened_pages=opened_pages,
            )
        finally:
            if tls_task is not None and not tls_task.done():
                tls_task.cancel()
            try:
                await pinned_client.aclose()
            except Exception:  # noqa: BLE001
                pass
            if page is not None:
                try:
                    await page.close()
                except PlaywrightError:
                    pass
            try:
                await context.close()
            except PlaywrightError:
                pass


def _dedupe_chain(items: list[dict]) -> list[dict]:
    chain: list[dict] = []
    for item in items:
        if not item.get("url"):
            continue
        if chain and chain[-1]["url"] == item["url"]:
            chain[-1] = item
        else:
            chain.append(item)
    return chain
