"""Regression tests for GitHub Should-Fix issues #18 (async DNS) and #19 (302 SSRF)."""
from __future__ import annotations

import asyncio
import socket
import time
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.config import load_settings
from app.services import sandbox as sb
from app.services.scan_service import ScanRejectedError, ScanService
from app.services.url_guard import GuardResult, UrlGuard
from app.storage import CaseStore


@pytest.mark.asyncio
async def test_issue_18_dns_lookup_does_not_block_event_loop(tmp_path: Path) -> None:
    settings = replace(
        load_settings(),
        data_dir=tmp_path / "dns_nonblock",
        visual_enabled=False,
        supabase_url=None,
    )
    guard = UrlGuard()
    service = ScanService(settings, MagicMock(), CaseStore(settings.data_dir), guard)

    def slow_dns(*_args, **_kwargs):
        time.sleep(0.35)
        raise socket.gaierror(-2, "Name or service not known")

    async def probe_loop() -> float:
        await asyncio.sleep(0.02)
        t0 = time.perf_counter()
        await asyncio.sleep(0)
        return (time.perf_counter() - t0) * 1000

    async def run_scan() -> str:
        try:
            await service.scan("https://dead-dns.invalid/", force_rescan=True)
            return "UNEXPECTED_OK"
        except ScanRejectedError as exc:
            return exc.code

    with patch.object(socket, "getaddrinfo", side_effect=slow_dns):
        scan_code, loop_ms = await asyncio.gather(run_scan(), probe_loop())

    assert scan_code == "DNS_FAILURE"
    assert loop_ms < 100.0


@pytest.mark.asyncio
async def test_issue_18_dns_timeout_raises_dns_timeout(tmp_path: Path) -> None:
    settings = replace(
        load_settings(),
        data_dir=tmp_path / "dns_timeout",
        visual_enabled=False,
        supabase_url=None,
    )
    guard = UrlGuard()
    service = ScanService(settings, MagicMock(), CaseStore(settings.data_dir), guard)

    async def fake_wait_for(coro, timeout=None):  # noqa: ANN001, ANN202
        if hasattr(coro, "close"):
            coro.close()
        raise TimeoutError("simulated DNS timeout")

    with patch("app.services.scan_service.asyncio.wait_for", side_effect=fake_wait_for):
        with pytest.raises(ScanRejectedError) as exc_info:
            await service.scan("https://slow-dns.example/", force_rescan=True)

    assert exc_info.value.code == "DNS_TIMEOUT"


@pytest.mark.asyncio
async def test_issue_19_redirect_302_to_private_ip_is_blocked_ssrf(tmp_path: Path) -> None:
    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            pass
        writer.write(
            b"HTTP/1.1 302 Found\r\n"
            b"Location: http://169.254.169.254/latest/meta-data/\r\n"
            b"Content-Length: 0\r\n"
            b"Connection: close\r\n\r\n"
        )
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    orig_args = list(sb._LAUNCH_ARGS)
    sb._LAUNCH_ARGS = [*orig_args, "--host-resolver-rules=MAP a.com 127.0.0.1"]

    settings = replace(
        load_settings(),
        data_dir=tmp_path / "ssrf_302",
        visual_enabled=False,
        supabase_url=None,
    )
    guard = UrlGuard(allowed_ports=(80, 443, port))
    orig_validate = guard.validate_target

    def patched_validate(parsed):  # noqa: ANN001, ANN202
        if parsed.host_ascii == "a.com":
            return GuardResult(parsed.requested_url, parsed, ("1.1.1.1",))
        return orig_validate(parsed)

    guard.validate_target = patched_validate  # type: ignore[method-assign]
    manager = sb.BrowserManager(settings, guard)
    service = ScanService(settings, manager, CaseStore(settings.data_dir), guard)
    try:
        result = await service.scan(f"http://a.com:{port}/", force_rescan=True)
    finally:
        sb._LAUNCH_ARGS = orig_args
        await manager.stop()
        server.close()
        await server.wait_closed()

    assert result["capture"]["status"] == "BLOCKED_SSRF"
    assert result["decision"]["verdict"] != "BENIGN"
