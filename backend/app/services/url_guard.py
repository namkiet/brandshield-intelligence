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
import hmac
import html as html_lib
import ipaddress
import os
import re
import socket
from dataclasses import dataclass
from urllib.parse import parse_qsl, quote, quote_plus, unquote, urlencode, urlsplit, urlunsplit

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
        "::ffff:0:0:0/96",  # IPv4-translated IPv6 (RFC 2765, e.g. ::ffff:0:127.0.0.1)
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

_SENSITIVE_KEY_TOKENS = frozenset(
    {
        "phone", "sdt", "tel", "mobile", "otp", "pin", "token", "auth",
        "session", "sid", "code", "secret", "key", "password", "passwd",
        "pwd", "cccd", "cmnd", "card", "email", "account", "signature", "sig",
    }
)
_SENSITIVE_KEY_COMPOUNDS = frozenset(
    {
        "apikey", "accesskey", "secretkey", "privatekey", "clientsecret",
        "accesstoken", "refreshtoken", "idtoken", "authtoken", "bearertoken",
        "csrftoken", "xsrftoken", "authorization", "sessionid", "sessiontoken",
        "verificationcode", "verifycode", "resetcode", "otpcode", "pincode",
        "cardnumber", "cardholder", "emailaddress", "accountnumber", "idcard",
    }
)
_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_KEY_SPLIT_RE = re.compile(r"[^a-z0-9]+")


def _is_sensitive_query_key(key: str) -> bool:
    """True only for credential-ish query keys, matched as words not substrings.

    Plain substring matching used to redact benign parameters such as
    ``author``, ``keyword``, ``hotel``, ``design``, ``postcode`` and ``zipcode``,
    and because any URL-derived secret suppresses the screenshot those harmless
    URLs also lost their evidence image.
    """
    raw = str(key or "").strip()
    if not raw:
        return False
    lowered = raw.lower()
    if lowered in _ASSET_CACHE_KEYS or lowered.startswith("utm_"):
        return False
    if lowered in _SENSITIVE_KEY_COMPOUNDS:
        return True
    parts: list[str] = []
    for chunk in _CAMEL_BOUNDARY_RE.split(raw):
        parts.extend(piece for piece in _KEY_SPLIT_RE.split(chunk.lower()) if piece)
    for piece in parts:
        if piece in _SENSITIVE_KEY_TOKENS:
            return True
        if len(piece) >= 5 and any(
            len(token) >= 5 and piece.endswith(token) for token in _SENSITIVE_KEY_TOKENS
        ):
            return True
    return False
_VN_PHONE_VALUE_RE = re.compile(r"^(?:\+?84|0)\d{9,10}$")


_ASSET_CACHE_KEYS = frozenset({"v", "ver", "version", "cb", "_", "t", "ts", "w", "h", "q", "fit", "auto", "dpr", "fmt", "quality"})
_SENSITIVE_PATH_PARENTS = frozenset(
    {
        "reset", "verify", "token", "invite", "magic", "auth", "activate",
        "confirm", "session", "sso", "callback", "oauth", "redirect", "authorize",
    }
)
# 3-part JWTs, 5-part JWEs and padding are all credentials.
_JWT_RE = re.compile(r"^eyJ[A-Za-z0-9_-]{4,}=*(?:\.[A-Za-z0-9_-]*=*){1,7}$")
_HEX12_RE = re.compile(r"^[0-9a-f]{12}$", re.IGNORECASE)

_REDACTION_SALT_ENV = "BRANDSHIELD_REDACTION_SALT"
_DEFAULT_SALT: bytes | None = None


def _salt_from_env() -> bytes | None:
    raw = os.environ.get(_REDACTION_SALT_ENV, "").strip()
    if not raw:
        return None
    if len(raw) == 64:
        try:
            return bytes.fromhex(raw)
        except ValueError:
            pass
    return raw.encode("utf-8")


def default_redaction_salt() -> bytes:
    """The single salt shared by sanitize_url() and ScanRedactionContext.

    Set BRANDSHIELD_REDACTION_SALT (hex or raw text) to keep hashes stable
    across restarts; otherwise a random per-process salt is used. It is never
    empty, so no code path falls back to an unsalted sha256 digest.
    """
    global _DEFAULT_SALT
    if _DEFAULT_SALT is None:
        _DEFAULT_SALT = _salt_from_env() or os.urandom(32)
    return _DEFAULT_SALT


def _redaction_token(value: str, salt: bytes) -> str:
    digest = hmac.new(salt, value.encode("utf-8"), hashlib.sha256).hexdigest()[:8]
    return f"redacted_{digest}"


def _is_token_value(value: str, *, key: str = "") -> bool:
    v = value.strip()
    if not v:
        return False
    # A JWT is a credential even under a cache-buster key such as t/v/ts.
    if _JWT_RE.fullmatch(v):
        return True
    k = key.lower()
    if k in _ASSET_CACHE_KEYS or k.startswith("utm_"):
        return False
    if len(v) >= 24 and re.fullmatch(r"[A-Za-z0-9\-_.=+/]+", v):
        return any(c.isdigit() for c in v) and any(c.isalpha() for c in v)
    return False


def _is_sensitive_path_segment(seg: str, prev_seg: str = "") -> bool:
    s = unquote(seg.strip())
    if not s:
        return False
    if _JWT_RE.fullmatch(s):
        return True
    if _HEX12_RE.fullmatch(s):
        return True
    if "." in s:
        return False
    # Multi-word lowercase hyphenated slugs (e.g. "case-4-partner-bank-biometric") are URL paths, not tokens.
    if s.count("-") >= 2 and s == s.lower() and "_" not in s:
        return False
    has_digit = any(c.isdigit() for c in s)
    has_alpha = any(c.isalpha() for c in s)
    if prev_seg.lower() in _SENSITIVE_PATH_PARENTS and len(s) >= 8 and has_digit and has_alpha:
        return True
    if len(s) >= 24 and has_digit and has_alpha and re.fullmatch(r"[A-Za-z0-9\-_.=+/]+", s):
        return True
    return False


def _sanitize_path(path: str, *, salt: bytes) -> str:
    if not path or "/" not in path:
        return path
    parts = path.split("/")
    out: list[str] = []
    for idx, seg in enumerate(parts):
        prev = parts[idx - 1] if idx > 0 else ""
        if seg and _is_sensitive_path_segment(seg, prev):
            out.append(_redaction_token(seg, salt))
        else:
            out.append(seg)
    return "/".join(out)


def sanitize_url(raw_url: str, *, salt: bytes | None = None) -> str:
    """Redact/hash sensitive query, path tokens, and drop fragments before DB/LLM/logs.

    Hashing always uses HMAC-SHA256 with the shared redaction salt, so the same
    secret yields the same token here and in ScanRedactionContext, and the
    digest cannot be precomputed offline the way the old bare sha256[:8] could.
    """
    raw = str(raw_url or "").strip()
    if not raw:
        return ""
    salt = salt or default_redaction_salt()
    try:
        parts = urlsplit(raw)
    except ValueError:
        return "[unparseable-url]"

    # Never echo user:pass@ userinfo, even though the guard rejects it upstream.
    netloc = parts.netloc.rsplit("@", 1)[-1] if "@" in parts.netloc else parts.netloc
    clean_path = _sanitize_path(parts.path, salt=salt)
    if not parts.query:
        return urlunsplit((parts.scheme, netloc, clean_path, "", ""))

    sanitized_pairs: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        is_sensitive_key = _is_sensitive_query_key(key)
        is_phone_val = bool(_VN_PHONE_VALUE_RE.fullmatch(value.strip()))
        is_long_token = _is_token_value(value, key=key)
        if is_sensitive_key or is_phone_val or is_long_token:
            if value:
                sanitized_pairs.append((key, _redaction_token(value, salt)))
            else:
                sanitized_pairs.append((key, "REDACTED"))
        else:
            sanitized_pairs.append((key, value))

    clean_query = urlencode(sanitized_pairs, doseq=True)
    return urlunsplit((parts.scheme, netloc, clean_path, clean_query, ""))


_URL_IN_TEXT_RE = re.compile(r"https?://[^\s\"'<>]+", re.IGNORECASE)


def _extract_url_secrets(raw_url: str, *, salt: bytes) -> dict[str, str]:
    """Return {secret_value: salted_redacted_replacement} for sensitive path/query/fragment values."""
    secrets: dict[str, str] = {}
    raw = str(raw_url or "").strip().rstrip(").,;")
    if not raw:
        return secrets
    try:
        parts = urlsplit(raw)
    except ValueError:
        # Fallback regex scrub so secrets in unparseable URLs still get redacted from logs/DOM.
        for m in re.finditer(r"([A-Za-z0-9_.-]+)=([^&#\s\"'<>]+)", raw):
            k, v = m.group(1), m.group(2).strip()
            if v and (
                _is_sensitive_query_key(k)
                or _VN_PHONE_VALUE_RE.fullmatch(v)
                or _is_token_value(v, key=k)
            ):
                tok = _redaction_token(v, salt)
                if len(v) >= 4:
                    secrets[v] = tok
                else:
                    secrets[f"{k}={v}"] = f"{k}={tok}"
        return secrets

    def _token_for(val: str) -> str:
        return _redaction_token(val, salt)

    def _add(val: str, *, key: str = "") -> None:
        v = val.strip()
        if not v:
            return
        token = _token_for(v)
        # Short plain words (e.g. ?auth=momo) must only match as key=value pairs,
        # otherwise global substring replacement corrupts domains like momo.vn.
        if len(v) < 4 or (len(v) < 8 and v.isalpha()):
            if key:
                secrets[f"{key}={v}"] = f"{key}={token}"
            return
        q_upper = quote(v, safe="")
        q_lower = re.sub(r"%[0-9A-F]{2}", lambda m: m.group(0).lower(), q_upper)
        for variant in (
            v,
            q_upper,
            q_lower,
            quote(q_upper, safe=""),
            quote_plus(v),
            html_lib.escape(v, quote=True),
        ):
            if len(variant) >= 4:
                secrets[variant] = token

    path_segs = parts.path.split("/") if parts.path else []
    for idx, seg in enumerate(path_segs):
        prev = path_segs[idx - 1] if idx > 0 else ""
        if seg and _is_sensitive_path_segment(seg, prev):
            _add(seg)

    if parts.query:
        for key, value in parse_qsl(parts.query, keep_blank_values=True):
            is_sensitive_key = _is_sensitive_query_key(key)
            is_phone_val = bool(_VN_PHONE_VALUE_RE.fullmatch(value.strip()))
            is_long_token = _is_token_value(value, key=key)
            if (is_sensitive_key or is_phone_val or is_long_token) and value.strip():
                _add(value, key=key)

    if parts.fragment:
        frag = unquote(parts.fragment.strip())
        if frag:
            if frag.startswith("/"):
                frag_path, _, frag_query = frag.partition("?")
            else:
                frag_path = ""
                frag_query = frag if "=" in frag else ""

            if frag_path:
                frag_segs = frag_path.split("/")
                for idx, seg in enumerate(frag_segs):
                    prev = frag_segs[idx - 1] if idx > 0 else ""
                    if seg and _is_sensitive_path_segment(seg, prev):
                        _add(seg)

            if frag_query:
                for k, v in parse_qsl(frag_query, keep_blank_values=False):
                    if (
                        _is_sensitive_query_key(k)
                        or _VN_PHONE_VALUE_RE.fullmatch(v.strip())
                        or _is_token_value(v, key=k)
                    ):
                        _add(v, key=k)
            elif not frag_path and (
                _JWT_RE.fullmatch(frag)
                or _HEX12_RE.fullmatch(frag)
                or (len(frag) >= 10 and any(c.isdigit() for c in frag) and any(c.isalpha() for c in frag) and (any(c.isupper() for c in frag) or "_" in frag or len(frag) >= 24))
            ):
                _add(frag)
    return secrets


class ScanRedactionContext:
    """Per-scan salted redactor that masks URL-derived secrets across DOM, HTML, dialogs, and LLM prompts."""

    def __init__(self, mapping: dict[str, str] | None = None, *, primary_secrets: set[str] | None = None, salt: bytes | None = None) -> None:
        self._mapping: dict[str, str] = dict(mapping or {})
        self._primary_secrets: set[str] = set(primary_secrets or ())
        # Same salt as sanitize_url() so both paths emit identical redacted_hash tokens.
        self._salt: bytes = salt or default_redaction_salt()

    def redact_url(self, raw_url: str) -> str:
        return sanitize_url(raw_url, salt=self._salt)

    @classmethod
    def from_scan(
        cls,
        *,
        urls: list[str] | None = None,
        text_blobs: list[object] | None = None,
    ) -> "ScanRedactionContext":
        salt = default_redaction_salt()
        mapping: dict[str, str] = {}
        primary_secrets: set[str] = set()
        for u in urls or []:
            extracted = _extract_url_secrets(u, salt=salt)
            mapping.update(extracted)
            primary_secrets.update(extracted.keys())

        extra_urls: list[str] = []
        for blob in text_blobs or []:
            if blob is None:
                continue
            blob_str = blob if isinstance(blob, str) else str(blob)
            extra_urls.extend(_URL_IN_TEXT_RE.findall(blob_str))
        for u in extra_urls:
            mapping.update(_extract_url_secrets(u, salt=salt))
        return cls(mapping, primary_secrets=primary_secrets, salt=salt)

    def has_secrets(self) -> bool:
        return bool(self._mapping)

    def has_primary_secrets(self) -> bool:
        return bool(self._primary_secrets)

    def contains_sensitive_reflection(self, value: object) -> bool:
        if not self._primary_secrets or value is None:
            return False
        text = value if isinstance(value, str) else str(value)
        return any(secret in text for secret in self._primary_secrets)

    def redact_text(self, text: str) -> str:
        if not self._mapping or not text:
            return text
        out = text
        for secret in sorted(self._mapping.keys(), key=len, reverse=True):
            if secret in out:
                out = out.replace(secret, self._mapping[secret])
        return out

    _PRESERVED_DICT_KEYS = frozenset(
        {
            "registered_domain",
            "final_host",
            "brand_id",
            "brand_name",
            "matched_brand",
            "official_domain",
            "verdict",
            "case_id",
            "source",
            "review_status",
        }
    )

    def redact_obj(self, obj: object):  # noqa: ANN201
        if not self._mapping:
            return obj
        if isinstance(obj, str):
            return self.redact_text(obj)
        if isinstance(obj, list):
            return [self.redact_obj(item) for item in obj]
        if isinstance(obj, tuple):
            return tuple(self.redact_obj(item) for item in obj)
        if isinstance(obj, dict):
            return {
                (self.redact_text(k) if isinstance(k, str) else k): (
                    v if isinstance(k, str) and k in self._PRESERVED_DICT_KEYS else self.redact_obj(v)
                )
                for k, v in obj.items()
            }
        return obj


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
