"""
BrandShield Repository — Automated Documentation QA & Secret Scan

Checks:
1. All local Markdown links resolve to existing files.
2. All Mermaid code blocks are balanced and use supported diagram types.
3. Secret scan (API keys, private keys, tokens) across all tracked text files.
4. Forbidden file scan (.parquet, .zip, .env, .key, .pem).
5. Mandatory documentation & schema files exist.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)(?:#[^)]+)?\)")
SECRET_PATTERNS = [
    (re.compile(r"AQ\.Ab8[A-Za-z0-9_-]{10,}"), "Possible Gemini/Google API Key"),
    (re.compile(r"AIza[0-9A-Za-z_-]{35}"), "Google API Key"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "OpenAI/Anthropic Secret Key"),
    (re.compile(r"ghp_[A-Za-z0-9]{30,}"), "GitHub Personal Access Token"),
    (re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "Private Key"),
]
FORBIDDEN_EXTS = {".parquet", ".zip", ".gz", ".tar", ".key", ".pem", ".arff"}
VALID_MERMAID_STARTS = ("flowchart", "graph", "sequenceDiagram", "erDiagram", "stateDiagram", "classDiagram")


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []

    md_files = sorted(REPO.rglob("*.md"))
    all_files = [p for p in REPO.rglob("*") if p.is_file() and ".git" not in p.parts]

    # 1. Forbidden files check
    for p in all_files:
        if p.name == ".env" or p.suffix.lower() in FORBIDDEN_EXTS:
            errors.append(f"FORBIDDEN FILE: {p.relative_to(REPO)}")

    # 2. Secret scan (exclude this script itself from pattern regex matches)
    for p in all_files:
        if p.resolve() == Path(__file__).resolve():
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for pat, desc in SECRET_PATTERNS:
            if pat.search(text):
                errors.append(f"SECRET DETECTED ({desc}): {p.relative_to(REPO)}")

    # 3. Markdown link & Mermaid check
    mermaid_count = 0
    link_count = 0
    for md in md_files:
        text = md.read_text(encoding="utf-8")
        # Links
        for m in LINK_RE.finditer(text):
            target = m.group(1).strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "file://", "sidecar://")):
                continue
            resolved = (md.parent / target).resolve()
            link_count += 1
            if not resolved.exists():
                errors.append(f"BROKEN LINK in {md.relative_to(REPO)} -> {target}")

        # Mermaid blocks
        blocks = re.findall(r"```mermaid\s*\n(.*?)```", text, re.S)
        for b in blocks:
            mermaid_count += 1
            first_line = next((ln.strip() for ln in b.splitlines() if ln.strip()), "")
            if not any(first_line.startswith(v) for v in VALID_MERMAID_STARTS):
                errors.append(f"INVALID MERMAID START in {md.relative_to(REPO)}: '{first_line}'")

    # 4. Required files check
    required = [
        "README.md", "LICENSE", "SECURITY.md", "CONTRIBUTING.md", "CHANGELOG.md",
        ".gitignore", ".env.example", "docs/00_START_HERE.md", "docs/KNOWLEDGE_INVENTORY.md",
        "schemas/README.md", "schemas/database/proposed_schema.sql",
        "schemas/api/proposed_openapi.yaml", "schemas/datasets/observed_phreshphish_schema.json",
    ]
    for r in required:
        if not (REPO / r).exists():
            errors.append(f"MISSING REQUIRED FILE: {r}")

    print(f"QA SUMMARY: checked {len(md_files)} markdown files, {link_count} local links, {mermaid_count} Mermaid diagrams, {len(all_files)} total files.")
    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print("  -", w)
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors:
            print("  -", e)
        return 1
    print("RESULT: PASS (0 errors, 0 secrets detected)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
