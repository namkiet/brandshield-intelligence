"""URL normalization and SSRF protection.

Two layers are used:
1. Pre-flight: the requested URL is parsed and its DNS answers are checked
   before a browser is launched.
2. Per-request: Playwright route interception re-checks every request
   (including redirects and subresources) against the same policy. This is
   important because Chromium resolves DNS independently of this process.

The guard intentionally allows only http/https on ports 80/443. Private,
loopback, link-local, CGNAT, metadata, multicast and reserved ranges are
blocked, including IPv4-mapped IPv6, 6to4 and NAT64 forms.
"""

from __future__ import annotations

import hashlib
import ipaddress
import re
import socket
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import idna

_WHITESPACE = re.compile(r"\s")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_HOST_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")

_BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "ip6-loopback",
    "metadata",
    "metadata.google.internal",
    "instance-data",
    "instance-data.ec2.internal",
}
_BLOCKED_HOST_SUFFIXES = (
    ".local",
    ".internal",
    ".localhost",
    ".home.arpa",
    ".lan",
)

_BLOCKED_V4 = tuple(
    ipaddress.ip_network(net)
    for net in (
        "0.0.0.0/8",
        "10.0.0.0/8",
        "100.64.0.0/10",  # CGNAT + Alibaba metadata 100.100.100.200
        "127.0.0.0/8",
        "169.254.0.0/16",  # link-local + cloud metadata
        "172.16.0.0/12",
        "192.0.0.0/24",
        "192.0.2.0/24",
        "192.168.0.0/16",
        "198.18.0.0/15",
        "198.51.100.0/24",
        "203.0.113.0/24",
        "224.0.0.0/4",
        "240.0.0.0/4",
    )
)
_BLOCKED_V6 = tuple(
    ipaddress.ip_network(net)
    for net in (
        "::/96",  # IPv4-compatible IPv6 (includes ::/128, ::127.0.0.1, ::10.0.0.1)
        "::/128",
        "::1/128",
        "100::/64",
        "2001::/32",  # Teredo
        "2001:db8::/32",
        "fc00::/7",
        "fe80::/10",
        "ff00::/8",
    )
)
_NAT64 = ipaddress.ip_network("64:ff9b::/96")

_SENSITIVE_QUERY_KEY_RE = re.compile(
    r"(phone|sdt|tel|mobile|otp|pin|token|auth|session|sid|code|secret|key|"
    r"password|passwd|pwd|cccd|cmnd|id_card|card|email|account|signature|sig)",
    re.IGNORECASE,
)
_VN_PHONE_VALUE_RE = re.compile(r"^(?:\+?84|0)\d{9,10}$")


def sanitize_url(raw_url: str) -> str:
    """Redact/hash sensitive query params and drop fragments before DB/LLM/logs."""
    raw = str(raw_url or "").strip()
    if not raw:
        return ""
    try:
        parts = urlsplit(raw)
    except ValueError:
        return raw

    if not parts.query:
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))

    sanitized_pairs: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        is_sensitive_key = bool(_SENSITIVE_QUERY_KEY_RE.search(key))
        is_phone_val = bool(_VN_PHONE_VALUE_RE.fullmatch(value.strip()))
        is_long_token = len(value) >= 24 and re.fullmatch(r"[A-Za-z0-9\-_.=+/]+", value) is not None
        if is_sensitive_key or is_phone_val or is_long_token:
            if value:
                digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8]
                sanitized_pairs.append((key, f"redacted_{digest}"))
            else:
                sanitized_pairs.append((key, "REDACTED"))
        else:
            sanitized_pairs.append((key, value))

    clean_query = urlencode(sanitized_pairs, doseq=True)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, clean_query, ""))


class GuardError(ValueError):
    """A URL failed validation. `code` is stable for the API contract."""

    def __init__(self, code: str, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail


@dataclass(frozen=True)
class ParsedTarget:
    requested_url: str
    normalized_url: str
    scheme: str
    host_ascii: str
    host_unicode: str
    port: int
    path: str
    query: str
    is_ip_literal: bool


@dataclass(frozen=True)
class GuardResult:
    requested_url: str
    target: ParsedTarget
    resolved_ips: tuple[str, ...]

    @property
    def normalized_url(self) -> str:
        return self.target.normalized_url

    @property
    def host(self) -> str:
        return self.target.host_ascii

    @property
    def port(self) -> int:
        return self.target.port


def parse_ip_literal(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    """Parse every common IP spelling, including browser-abused ones."""
    candidate = host.strip().strip("[]")
    if not candidate:
        return None

    try:
        return ipaddress.ip_address(candidate)
    except ValueError:
        pass

    # inet_aton accepts "127.1", "2130706433", "0x7f.0.0.1", octal forms...
    try:
        return ipaddress.IPv4Address(socket.inet_aton(candidate))
    except (OSError, ValueError):
        pass

    lowered = candidate.lower()
    try:
        if lowered.startswith("0x"):
            value = int(lowered, 16)
        elif lowered.isdigit():
            value = int(lowered, 10)
        else:
            return None
    except ValueError:
        return None

    if 0 <= value <= 0xFFFFFFFF:
        return ipaddress.IPv4Address(value)
    return None


def is_blocked_ip(ip: str | ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, str):
        try:
            ip = ipaddress.ip_address(ip)
        except ValueError:
            return True

    if isinstance(ip, ipaddress.IPv6Address):
        mapped = ip.ipv4_mapped
        if mapped is not None:
            return is_blocked_ip(mapped)
        sixtofour = ip.sixtofour
        if sixtofour is not None:
            return is_blocked_ip(sixtofour)
        if ip.teredo is not None:
            return True
        if ip in _NAT64:
            embedded = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
            return is_blocked_ip(embedded)
        return any(ip in net for net in _BLOCKED_V6)

    return any(ip in net for net in _BLOCKED_V4)


class UrlGuard:
    def __init__(
        self,
        *,
        max_url_length: int = 2048,
        allowed_ports: tuple[int, ...] = (80, 443),
        allow_private: bool = False,
    ) -> None:
        self.max_url_length = max_url_length
        self.allowed_ports = allowed_ports
        self.allow_private = allow_private

    def inspect(self, raw: str, *, add_scheme: bool = True) -> ParsedTarget:
        if not isinstance(raw, str):
            raise GuardError("INVALID_URL", "URL phải là chuỗi.")

        value = raw.strip()
        if not value:
            raise GuardError("INVALID_URL", "URL rỗng.")
        if len(value) > self.max_url_length:
            raise GuardError(
                "URL_TOO_LONG",
                f"URL vượt quá {self.max_url_length} ký tự.",
            )
        if _CONTROL.search(value) or _WHITESPACE.search(value):
            raise GuardError("INVALID_URL", "URL chứa khoảng trắng hoặc ký tự điều khiển.")
        if "\\" in value:
            raise GuardError("INVALID_URL", "URL chứa dấu gạch chéo ngược.")

        if add_scheme and "://" not in value:
            scheme_like = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):", value)
            if scheme_like and "." not in scheme_like.group(1):
                # e.g. javascript:..., file:..., mailto:..., data:...
                raise GuardError(
                    "UNSUPPORTED_SCHEME",
                    f"Chỉ chấp nhận http/https, nhận được '{scheme_like.group(1).lower()}'.",
                )
            value = "https://" + value

        try:
            parts = urlsplit(value)
        except ValueError as exc:
            raise GuardError("INVALID_URL", "Không phân tích được URL.", str(exc)) from exc

        scheme = parts.scheme.lower()
        if scheme not in {"http", "https"}:
            raise GuardError(
                "UNSUPPORTED_SCHEME",
                f"Chỉ chấp nhận http/https, nhận được '{scheme or '(trống)'}'.",
            )

        if not parts.netloc:
            raise GuardError("INVALID_URL", "URL thiếu tên miền.")
        if "@" in parts.netloc or parts.username is not None or parts.password is not None:
            raise GuardError(
                "CREDENTIALS_IN_URL",
                "URL chứa thông tin đăng nhập (user:pass@host) — bị chặn.",
            )
        if "%" in parts.netloc:
            raise GuardError("INVALID_URL", "Tên miền chứa ký tự mã hoá '%' — bị chặn.")

        try:
            raw_port = parts.port
        except ValueError as exc:
            raise GuardError("INVALID_PORT", "Cổng trong URL không hợp lệ.", str(exc)) from exc

        default_port = 443 if scheme == "https" else 80
        port = default_port if raw_port is None else raw_port
        if port not in self.allowed_ports:
            raise GuardError(
                "BLOCKED_PORT",
                f"Cổng {port} không được phép; chỉ cho phép {', '.join(map(str, self.allowed_ports))}.",
            )

        host_unicode = (parts.hostname or "").rstrip(".")
        if not host_unicode:
            raise GuardError("INVALID_URL", "URL thiếu hostname.")

        ip_literal = parse_ip_literal(host_unicode)
        if ip_literal is not None:
            host_ascii = str(ip_literal)
            is_ip_literal = True
        else:
            try:
                host_ascii = idna.encode(host_unicode, uts46=True).decode("ascii").lower()
            except (idna.IDNAError, UnicodeError) as exc:
                raise GuardError(
                    "INVALID_HOST",
                    f"Tên miền '{host_unicode}' không hợp lệ.",
                    str(exc),
                ) from exc
            is_ip_literal = False

            labels = host_ascii.split(".")
            if len(host_ascii) > 253 or any(
                not label or len(label) > 63 or not _HOST_LABEL.match(label)
                for label in labels
            ):
                raise GuardError("INVALID_HOST", f"Tên miền '{host_ascii}' không hợp lệ.")

        host_for_netloc = f"[{host_ascii}]" if ":" in host_ascii else host_ascii
        netloc = host_for_netloc if port == default_port else f"{host_for_netloc}:{port}"
        path = parts.path or "/"
        query = parts.query
        normalized_url = urlunsplit((scheme, netloc, path, query, ""))

        return ParsedTarget(
            requested_url=raw,
            normalized_url=normalized_url,
            scheme=scheme,
            host_ascii=host_ascii,
            host_unicode=host_unicode,
            port=port,
            path=path,
            query=query,
            is_ip_literal=is_ip_literal,
        )

    def inspect_request(self, url: str) -> ParsedTarget:
        """Inspect an absolute request URL emitted by the browser."""
        return self.inspect(url, add_scheme=False)

    def resolve(self, host: str, port: int) -> tuple[str, ...]:
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise GuardError(
                "DNS_FAILURE",
                f"Không phân giải được tên miền '{host}'.",
                str(exc),
            ) from exc

        ips: list[str] = []
        for info in infos:
            address = str(info[4][0]).split("%", 1)[0]
            try:
                ip = ipaddress.ip_address(address)
            except ValueError:
                continue
            text = str(ip)
            if text not in ips:
                ips.append(text)

        if not ips:
            raise GuardError("DNS_FAILURE", f"Tên miền '{host}' không có bản ghi IP.")

        if not self.allow_private:
            for text in ips:
                if is_blocked_ip(text):
                    raise GuardError(
                        "BLOCKED_IP",
                        f"Tên miền '{host}' trỏ tới địa chỉ nội bộ/bị chặn ({text}).",
                    )
        return tuple(ips)

    def _check_hostname(self, host: str) -> None:
        lowered = host.lower().rstrip(".")
        if lowered in _BLOCKED_HOSTNAMES or any(
            lowered.endswith(suffix) for suffix in _BLOCKED_HOST_SUFFIXES
        ):
            raise GuardError(
                "BLOCKED_HOST",
                f"Hostname nội bộ '{host}' bị chặn.",
            )

    def validate_target(self, target: ParsedTarget) -> GuardResult:
        if not self.allow_private:
            self._check_hostname(target.host_ascii)
        if target.is_ip_literal:
            ip = ipaddress.ip_address(target.host_ascii)
            if not self.allow_private and is_blocked_ip(ip):
                raise GuardError(
                    "BLOCKED_IP",
                    f"Địa chỉ IP {ip} nằm trong dải nội bộ/bị chặn.",
                )
            ips = (str(ip),)
        else:
            ips = self.resolve(target.host_ascii, target.port)
        return GuardResult(
            requested_url=target.requested_url,
            target=target,
            resolved_ips=ips,
        )

    def validate(self, raw: str) -> GuardResult:
        return self.validate_target(self.inspect(raw))
