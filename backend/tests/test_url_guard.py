from __future__ import annotations

import ipaddress
import socket

import pytest

from app.services.url_guard import (
    GuardError,
    UrlGuard,
    is_blocked_ip,
    parse_ip_literal,
)


@pytest.fixture()
def guard() -> UrlGuard:
    return UrlGuard()


@pytest.mark.parametrize(
    ("raw", "expected_code"),
    [
        ("http://127.0.0.1/", "BLOCKED_IP"),
        ("http://127.1/", "BLOCKED_IP"),
        ("http://2130706433/", "BLOCKED_IP"),
        ("http://0x7f000001/", "BLOCKED_IP"),
        ("http://[::1]/", "BLOCKED_IP"),
        ("http://[::ffff:127.0.0.1]/", "BLOCKED_IP"),
        ("http://169.254.169.254/latest/meta-data/", "BLOCKED_IP"),
        ("http://10.0.0.1/", "BLOCKED_IP"),
        ("http://192.168.1.1/", "BLOCKED_IP"),
        ("http://100.100.100.200/", "BLOCKED_IP"),
        ("http://localhost/", "BLOCKED_HOST"),
        ("http://router.local/", "BLOCKED_HOST"),
        ("http://metadata.google.internal/", "BLOCKED_HOST"),
        ("http://example.com:22/", "BLOCKED_PORT"),
        ("http://example.com:8080/", "BLOCKED_PORT"),
        ("file:///C:/Windows/win.ini", "UNSUPPORTED_SCHEME"),
        ("ftp://example.com/file", "UNSUPPORTED_SCHEME"),
        ("javascript:alert(1)", "UNSUPPORTED_SCHEME"),
        ("http://user:pass@example.com/", "CREDENTIALS_IN_URL"),
        ("https://example.com\\@127.0.0.1/", "INVALID_URL"),
        ("https://exa mple.com/", "INVALID_URL"),
    ],
)
def test_blocked_targets(guard: UrlGuard, raw: str, expected_code: str) -> None:
    with pytest.raises(GuardError) as exc_info:
        guard.validate(raw)
    assert exc_info.value.code == expected_code


def test_dns_based_bypass_is_blocked(guard: UrlGuard, monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_getaddrinfo(host: str, port: int, **kwargs: object):
        assert host == "evil.example"
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port)),
        ]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    with pytest.raises(GuardError) as exc_info:
        guard.validate("https://evil.example/")
    assert exc_info.value.code == "BLOCKED_IP"


def test_normalizes_bare_domain(guard: UrlGuard, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard, "resolve", lambda host, port: ("93.184.216.34",))
    result = guard.validate("example.com")
    assert result.normalized_url == "https://example.com/"
    assert result.host == "example.com"
    assert result.port == 443
    assert result.resolved_ips == ("93.184.216.34",)


def test_strips_fragment_and_keeps_query(guard: UrlGuard, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard, "resolve", lambda host, port: ("93.184.216.34",))
    result = guard.validate("http://example.com/login?next=1#frag")
    assert result.normalized_url == "http://example.com/login?next=1"
    assert result.port == 80


def test_idna_host(guard: UrlGuard, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard, "resolve", lambda host, port: ("93.184.216.34",))
    result = guard.validate("https://momo.vn")
    assert result.host == "momo.vn"
    assert result.target.host_unicode == "momo.vn"


def test_unicode_host_is_punycoded(guard: UrlGuard, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(guard, "resolve", lambda host, port: ("93.184.216.34",))
    result = guard.validate("https://m\u00f6mo.vn/")
    assert result.host.startswith("xn--")


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("127.0.0.1", True),
        ("10.1.2.3", True),
        ("169.254.169.254", True),
        ("192.168.0.10", True),
        ("100.100.100.200", True),
        ("::1", True),
        ("fe80::1", True),
        ("::ffff:192.168.1.1", True),
        ("2002:7f00:1::", True),
        ("93.184.216.34", False),
        ("1.1.1.1", False),
        ("2606:4700:4700::1111", False),
    ],
)
def test_ip_policy(value: str, expected: bool) -> None:
    assert is_blocked_ip(value) is expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("127.0.0.1", "127.0.0.1"),
        ("127.1", "127.0.0.1"),
        ("2130706433", "127.0.0.1"),
        ("0x7f000001", "127.0.0.1"),
        ("::1", "::1"),
        ("example.com", None),
    ],
)
def test_ip_literal_parsing(value: str, expected: str | None) -> None:
    parsed = parse_ip_literal(value)
    assert (str(parsed) if parsed else None) == expected


def test_public_ip_literal_is_allowed(guard: UrlGuard) -> None:
    result = guard.validate("http://93.184.216.34/")
    assert result.target.is_ip_literal is True
    assert result.resolved_ips == ("93.184.216.34",)
    assert ipaddress.ip_address(result.resolved_ips[0]).is_global
