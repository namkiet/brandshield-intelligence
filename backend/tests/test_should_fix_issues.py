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
    secret_hits: list[bytes] = []

    async def handle_secret(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            data = await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            data = b""
        secret_hits.append(data)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 6\r\nConnection: close\r\n\r\nSECRET")
        await writer.drain()
        writer.close()

    secret_server = await asyncio.start_server(handle_secret, "127.0.0.1", 0)
    secret_port = secret_server.sockets[0].getsockname()[1]

    redirect_hits: list[bytes] = []

    async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            data = await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            data = b""
        redirect_hits.append(data)
        writer.write(
            (
                "HTTP/1.1 302 Found\r\n"
                f"Location: http://127.0.0.1:{secret_port}/internal-secret\r\n"
                "Content-Length: 0\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
        )
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]

    settings = replace(
        load_settings(),
        data_dir=tmp_path / "ssrf_302",
        visual_enabled=False,
        supabase_url=None,
    )
    guard = UrlGuard(allowed_ports=(80, 443, port, secret_port))
    orig_validate = guard.validate_target

    def patched_validate(parsed):  # noqa: ANN001, ANN202
        # Allow ONLY the initial attacker redirector on `port`; `secret_port` must be blocked by orig_validate.
        if parsed.host_ascii == "127.0.0.1" and parsed.port == port:
            return GuardResult(parsed.requested_url, parsed, ("1.1.1.1",))
        return orig_validate(parsed)

    guard.validate_target = patched_validate  # type: ignore[method-assign]
    manager = sb.BrowserManager(settings, guard)
    service = ScanService(settings, manager, CaseStore(settings.data_dir), guard)
    try:
        result = await service.scan(f"http://127.0.0.1:{port}/", force_rescan=True)
    finally:
        await manager.stop()
        server.close()
        await server.wait_closed()
        secret_server.close()
        await secret_server.wait_closed()

    assert len(redirect_hits) >= 1, "Initial redirector server was never reached"
    assert len(secret_hits) == 0, "Chromium connected to internal redirect target before SSRF block"
    assert result["capture"]["status"] == "BLOCKED_SSRF"
    assert result["decision"]["verdict"] != "BENIGN"


@pytest.mark.asyncio
async def test_issue_19_two_hop_redirect_document_and_img_ssrf_blocked(tmp_path: Path) -> None:
    """Both 2-hop main-document redirects and 2-hop <img> redirects must never hit internal IPs."""
    secret_hits: list[bytes] = []
    hop1_hits: list[bytes] = []
    hop2_hits: list[bytes] = []

    async def handle_secret(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            data = await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            data = b""
        secret_hits.append(data)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 6\r\nConnection: close\r\n\r\nSECRET")
        await writer.drain()
        writer.close()

    secret_server = await asyncio.start_server(handle_secret, "127.0.0.1", 0)
    secret_port = secret_server.sockets[0].getsockname()[1]

    async def handle_hop2(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            data = await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            data = b""
        hop2_hits.append(data)
        writer.write(
            (
                "HTTP/1.1 302 Found\r\n"
                f"Location: http://127.0.0.1:{secret_port}/internal-secret\r\n"
                "Content-Length: 0\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
        )
        await writer.drain()
        writer.close()

    hop2_server = await asyncio.start_server(handle_hop2, "127.0.0.1", 0)
    hop2_port = hop2_server.sockets[0].getsockname()[1]

    async def handle_hop1(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            data = await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            data = b""
        hop1_hits.append(data)
        writer.write(
            (
                "HTTP/1.1 302 Found\r\n"
                f"Location: http://127.0.0.1:{hop2_port}/hop2\r\n"
                "Content-Length: 0\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
        )
        await writer.drain()
        writer.close()

    hop1_server = await asyncio.start_server(handle_hop1, "127.0.0.1", 0)
    hop1_port = hop1_server.sockets[0].getsockname()[1]

    async def handle_page(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await asyncio.wait_for(reader.read(512), timeout=1.0)
        except Exception:  # noqa: BLE001
            pass
        body = (
            f'<html><body><h1>Test</h1><img src="http://127.0.0.1:{hop1_port}/pic.png"></body></html>'
        ).encode("utf-8")
        writer.write(
            (
                "HTTP/1.1 200 OK\r\n"
                "Content-Type: text/html; charset=utf-8\r\n"
                f"Content-Length: {len(body)}\r\n"
                "Connection: close\r\n\r\n"
            ).encode("ascii")
            + body
        )
        await writer.drain()
        writer.close()

    page_server = await asyncio.start_server(handle_page, "127.0.0.1", 0)
    page_port = page_server.sockets[0].getsockname()[1]

    settings = replace(
        load_settings(),
        data_dir=tmp_path / "ssrf_2hop",
        visual_enabled=False,
        supabase_url=None,
        gemini_api_key="",
        gemini_api_keys=(),
        groq_api_key="",
        groq_api_keys=(),
    )
    allowed = (80, 443, page_port, hop1_port, hop2_port, secret_port)
    guard = UrlGuard(allowed_ports=allowed)
    orig_validate = guard.validate_target

    def patched_validate(parsed):  # noqa: ANN001, ANN202
        if parsed.host_ascii == "127.0.0.1" and parsed.port in (page_port, hop1_port, hop2_port):
            return GuardResult(parsed.requested_url, parsed, ("1.1.1.1",))
        return orig_validate(parsed)

    guard.validate_target = patched_validate  # type: ignore[method-assign]
    manager = sb.BrowserManager(settings, guard)
    service = ScanService(settings, manager, CaseStore(settings.data_dir), guard)
    try:
        # 1) 2-hop main-document redirect: hop1 -> hop2 -> secret_port
        doc_res = await service.scan(f"http://127.0.0.1:{hop1_port}/", force_rescan=True)
        assert len(hop1_hits) >= 1
        assert len(hop2_hits) >= 1
        assert len(secret_hits) == 0, "2-hop document redirect reached internal secret"
        assert doc_res["capture"]["status"] == "BLOCKED_SSRF"

        # 2) 2-hop <img> subresource redirect: page -> <img hop1> -> hop2 -> secret_port
        hop1_hits.clear()
        hop2_hits.clear()
        img_res = await service.scan(f"http://127.0.0.1:{page_port}/", force_rescan=True)
        assert img_res["capture"]["status"] == "OK"
        assert len(hop1_hits) >= 1
        assert len(hop2_hits) >= 1
        assert len(secret_hits) == 0, "2-hop <img> redirect reached internal secret"
    finally:
        await manager.stop()
        for srv in (page_server, hop1_server, hop2_server, secret_server):
            srv.close()
            await srv.wait_closed()
