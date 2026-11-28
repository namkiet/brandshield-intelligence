"""N1.1 self-check: prove the SSRF guard blocks internal targets and bad URLs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from app.services.url_guard import GuardError, UrlGuard  # noqa: E402

BLOCKED = [
    ("http://127.0.0.1/", {"BLOCKED_IP"}),
    ("http://127.1/", {"BLOCKED_IP"}),
    ("http://2130706433/", {"BLOCKED_IP"}),
    ("http://0x7f000001/", {"BLOCKED_IP"}),
    ("http://[::1]/", {"BLOCKED_IP"}),
    ("http://169.254.169.254/latest/meta-data/", {"BLOCKED_IP"}),
    ("http://10.0.0.1/", {"BLOCKED_IP"}),
    ("http://192.168.1.1/", {"BLOCKED_IP"}),
    ("http://100.100.100.200/", {"BLOCKED_IP"}),
    ("http://localhost/", {"BLOCKED_HOST"}),
    ("http://router.local/", {"BLOCKED_HOST"}),
    ("http://metadata.google.internal/", {"BLOCKED_HOST"}),
    ("http://127.0.0.1.nip.io/", {"BLOCKED_IP"}),
    # Some public DNS resolvers refuse link-local names; DNS_FAILURE is still safe.
    ("http://169.254.169.254.nip.io/", {"BLOCKED_IP", "DNS_FAILURE"}),
    ("file:///C:/Windows/win.ini", {"UNSUPPORTED_SCHEME"}),
    ("javascript:alert(1)", {"UNSUPPORTED_SCHEME"}),
    ("http://user:pass@example.com/", {"CREDENTIALS_IN_URL"}),
    ("http://example.com:22/", {"BLOCKED_PORT"}),
    ("http://example.com:8080/", {"BLOCKED_PORT"}),
]

ALLOWED = [
    "https://momo.vn",
    "https://vnexpress.net",
    "https://example.com",
]


def main() -> int:
    guard = UrlGuard()
    failures = 0

    print("BrandShield N1.1 — SSRF guard self-check")
    print("=" * 78)
    print("BLOCKED TARGETS")
    for raw, expected in BLOCKED:
        try:
            guard.validate(raw)
        except GuardError as exc:
            ok = exc.code in expected
            print(f"[{'PASS' if ok else 'FAIL'}] {raw:52s} -> {exc.code}")
            if not ok:
                print(f"         expected {'/'.join(sorted(expected))}, got {exc.code}: {exc.message}")
                failures += 1
        else:
            print(f"[FAIL] {raw:52s} -> ALLOWED (expected {'/'.join(sorted(expected))})")
            failures += 1

    print()
    print("ALLOWED TARGETS")
    for raw in ALLOWED:
        try:
            result = guard.validate(raw)
        except GuardError as exc:
            print(f"[FAIL] {raw:52s} -> {exc.code}: {exc.message}")
            failures += 1
        else:
            print(f"[PASS] {raw:52s} -> {', '.join(result.resolved_ips)}")

    print()
    if failures:
        print(f"RESULT: FAIL ({failures} problem(s))")
        return 1
    print("RESULT: PASS — all internal/bad targets blocked, public targets allowed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
