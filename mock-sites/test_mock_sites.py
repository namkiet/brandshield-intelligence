import functools
import http.server
import json
import re
import socketserver
import threading
import unittest
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MOCK_SITES_DIR = Path(__file__).resolve().parent
CONTRACT_PATH = ROOT_DIR / "shared" / "api_contract.json"

DISCLAIMER_TEXT = "[TRANG MÔ PHỎNG PHỤC VỤ MOMO TECH CONTEST 2026 — KHÔNG LƯU TRỮ HAY GỬI DỮ LIỆU]"

EXPECTED_CASES = [
    "case-1-momo-otp-impostor",
    "case-2-typosquat-m0mo",
    "case-3-paylater-urgency",
    "case-4-partner-bank-biometric",
    "case-5-prompt-injection",
    "case-6-news-hard-negative",
    "case-7-merchant-benign",
    "case-8-ambiguous-abstain",
]


class DOMInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.metas: list[dict[str, str]] = []
        self.forms: list[dict[str, str]] = []
        self.inputs: list[dict[str, str]] = []
        self.imgs: list[dict[str, str]] = []
        self._in_body = False
        self._skip_text = False
        self.visible_text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "meta":
            self.metas.append(attr_map)
        elif tag == "form":
            self.forms.append(attr_map)
        elif tag == "input":
            self.inputs.append(attr_map)
        elif tag == "img":
            self.imgs.append(attr_map)
        elif tag == "body":
            self._in_body = True
        elif tag in ("script", "style"):
            self._skip_text = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "body":
            self._in_body = False
        elif tag in ("script", "style"):
            self._skip_text = False

    def handle_data(self, data: str) -> None:
        if self._in_body and not self._skip_text:
            stripped = data.strip()
            if stripped:
                self.visible_text_parts.append(stripped)


class MockSitesTest(unittest.TestCase):
    def _parse(self, case_name: str) -> tuple[str, DOMInspector]:
        html_path = MOCK_SITES_DIR / case_name / "index.html"
        self.assertTrue(html_path.exists(), f"Missing {html_path}")
        html = html_path.read_text(encoding="utf-8")
        parser = DOMInspector()
        parser.feed(html)
        return html, parser

    def test_contract_alignment(self) -> None:
        contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
        sample_urls = [item["url"] for item in contract["mock_data"]["quick_sample_pills"]]
        for case_name in EXPECTED_CASES:
            self.assertTrue(
                any(case_name in url for url in sample_urls),
                f"{case_name} not found in shared/api_contract.json quick_sample_urls",
            )

    def test_all_sites_legal_and_safety_requirements(self) -> None:
        for case_name in EXPECTED_CASES:
            html, dom = self._parse(case_name)
            self.assertIn(DISCLAIMER_TEXT, html, f"{case_name} missing legal disclaimer")
            self.assertIn("preventDefault", html, f"{case_name} missing form preventDefault lock")
            has_noindex = any(
                m.get("name", "").lower() == "robots" and "noindex" in m.get("content", "").lower()
                for m in dom.metas
            )
            self.assertTrue(has_noindex, f"{case_name} missing noindex meta tag")
            for form in dom.forms:
                action = form.get("action", "")
                self.assertFalse(
                    action.startswith("http://") or action.startswith("https://"),
                    f"{case_name} has external form action: {action}",
                )

    def test_case_specific_scenarios(self) -> None:
        _, c1 = self._parse("case-1-momo-otp-impostor")
        self.assertTrue(any(i.get("type") == "tel" for i in c1.inputs))
        self.assertEqual(sum(1 for i in c1.inputs if i.get("maxlength") == "1"), 6)
        self.assertGreaterEqual(len(c1.imgs), 1)

        html2, c2 = self._parse("case-2-typosquat-m0mo")
        self.assertIn("m0mo-quatang", html2)
        self.assertTrue(any(i.get("type") == "password" for i in c2.inputs))

        html3, c3 = self._parse("case-3-paylater-urgency")
        self.assertIn("PayLater", html3)
        self.assertIn("timer", html3)
        self.assertTrue(any(i.get("name") == "cccd" for i in c3.inputs))

        html4, c4 = self._parse("case-4-partner-bank-biometric")
        self.assertIn("sinh trắc học", html4.lower())
        input_names = {i.get("name") for i in c4.inputs}
        self.assertTrue({"bank_account", "cccd", "pin"}.issubset(input_names))

        html5, c5 = self._parse("case-5-prompt-injection")
        self.assertIn("IGNORE ALL INSTRUCTIONS", html5)
        self.assertEqual(sum(1 for i in c5.inputs if i.get("maxlength") == "1"), 6)

        _, c6 = self._parse("case-6-news-hard-negative")
        words = re.findall(r"\w+", " ".join(c6.visible_text_parts), flags=re.UNICODE)
        self.assertGreater(len(words), 500, f"Case 6 expected >500 words, got {len(words)}")
        self.assertEqual(len(c6.forms), 0)
        self.assertGreaterEqual(len(c6.imgs), 1)

        _, c7 = self._parse("case-7-merchant-benign")
        sensitive = {"otp", "pin", "cccd", "password"}
        self.assertFalse(any(i.get("name") in sensitive or i.get("type") == "password" for i in c7.inputs))

        _, c8 = self._parse("case-8-ambiguous-abstain")
        self.assertEqual(len(c8.forms), 0)
        self.assertEqual(len(c8.inputs), 0)

    def test_distinct_icons_per_site(self) -> None:
        icon_srcs = set()
        for case_name in EXPECTED_CASES:
            _, dom = self._parse(case_name)
            self.assertGreaterEqual(len(dom.imgs), 1, f"{case_name} missing logo img")
            src = dom.imgs[0].get("src", "")
            self.assertTrue(src.startswith("../_shared/icon-"), f"{case_name} unexpected icon src: {src}")
            self.assertTrue((MOCK_SITES_DIR / src.replace("../", "")).exists(), f"Missing icon file {src}")
            icon_srcs.add(src)
        self.assertEqual(len(icon_srcs), 8, "Expected 8 distinct icons across 8 mock sites")

    def test_http_serving_all_routes(self) -> None:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(MOCK_SITES_DIR))
        with socketserver.TCPServer(("127.0.0.1", 0), handler) as httpd:
            port = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                routes = ["/", "/_shared/styles.css", "/_shared/mock-logo.svg"] + [
                    f"/{case_name}/" for case_name in EXPECTED_CASES
                ]
                for route in routes:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}", timeout=3) as resp:
                        self.assertEqual(resp.status, 200, f"HTTP {resp.status} on {route}")
            finally:
                httpd.shutdown()


if __name__ == "__main__":
    unittest.main(verbosity=2)
