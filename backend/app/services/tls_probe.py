from __future__ import annotations

import socket
import ssl
from datetime import datetime, timezone
from urllib.parse import urlsplit

from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.x509.oid import NameOID


def _first_name(name: x509.Name, oid: x509.ObjectIdentifier) -> str:
    attrs = name.get_attributes_for_oid(oid)
    return str(attrs[0].value) if attrs else ""


def _san_dns_names(cert: x509.Certificate) -> list[str]:
    try:
        ext = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName)
    except x509.ExtensionNotFound:
        return []
    return [str(value) for value in ext.value.get_values_for_type(x509.DNSName)][:50]


def _match_hostname(host: str, sans: list[str], common_name: str) -> bool:
    host = host.lower().rstrip(".")
    candidates = [name.lower().rstrip(".") for name in sans]
    if common_name:
        candidates.append(common_name.lower().rstrip("."))

    for name in candidates:
        if not name:
            continue
        if name == host:
            return True
        if name.startswith("*."):
            suffix = name[2:]
            if not host.endswith("." + suffix):
                continue
            prefix = host[: -(len(suffix) + 1)]
            if prefix and "." not in prefix:
                return True
    return False


def _not_after(cert: x509.Certificate) -> datetime:
    value = getattr(cert, "not_valid_after_utc", None)
    if value is not None:
        return value
    return cert.not_valid_after.replace(tzinfo=timezone.utc)


def _not_before(cert: x509.Certificate) -> datetime:
    value = getattr(cert, "not_valid_before_utc", None)
    if value is not None:
        return value
    return cert.not_valid_before.replace(tzinfo=timezone.utc)


def probe_tls(url: str, timeout: float = 3.0, *, pinned_ip: str | None = None) -> dict:
    """Fetch certificate metadata without failing on invalid/self-signed certs."""
    parts = urlsplit(url)
    if parts.scheme != "https":
        return {"skipped": True, "reason": "not_https"}

    host = parts.hostname or ""
    port = parts.port or 443
    connect_host = pinned_ip or host
    result: dict = {"host": host, "port": port, "error": None}

    try:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        with socket.create_connection((connect_host, port), timeout=timeout) as raw_sock:
            with context.wrap_socket(raw_sock, server_hostname=host) as tls_sock:
                der = tls_sock.getpeercert(binary_form=True)
                result["protocol"] = tls_sock.version()
                cipher = tls_sock.cipher()
                result["cipher"] = cipher[0] if cipher else None

        if not der:
            result["error"] = "empty_certificate"
            return result

        cert = x509.load_der_x509_certificate(der, default_backend())
        subject_cn = _first_name(cert.subject, NameOID.COMMON_NAME)
        issuer_cn = _first_name(cert.issuer, NameOID.COMMON_NAME)
        issuer_org = _first_name(cert.issuer, NameOID.ORGANIZATION_NAME)
        sans = _san_dns_names(cert)
        not_before = _not_before(cert)
        not_after = _not_after(cert)
        now = datetime.now(timezone.utc)

        result.update(
            {
                "subject_cn": subject_cn,
                "issuer_cn": issuer_cn,
                "issuer_org": issuer_org,
                "sans": sans,
                "not_before": not_before.isoformat(),
                "not_after": not_after.isoformat(),
                "days_remaining": max(0, (not_after - now).days),
                "expired": not_after < now,
                "not_yet_valid": not_before > now,
                "hostname_matches": _match_hostname(host, sans, subject_cn),
                "self_signed": cert.issuer == cert.subject,
                "serial_number": format(cert.serial_number, "x")[:64],
                "sha256_fingerprint": cert.fingerprint(hashes.SHA256()).hex(),
            }
        )
    except Exception as exc:  # noqa: BLE001 - TLS failures must not break the scan
        result["error"] = f"{type(exc).__name__}: {exc}"

    return result
