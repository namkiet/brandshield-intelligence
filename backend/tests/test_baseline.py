from __future__ import annotations

import idna
import pytest

from app.services.baseline import Tier1Analyzer


def make_dom(title: str = "", text: str = "", **extra) -> dict:
    dom = {
        "title": title,
        "text_excerpt": text,
        "counts": {"forms": 0, "password_fields": 0, "otp_like_fields": 0},
    }
    dom.update(extra)
    return dom


@pytest.fixture(scope="module")
def analyzer() -> Tier1Analyzer:
    return Tier1Analyzer()


def analyze(analyzer: Tier1Analyzer, host: str, dom: dict, url: str | None = None) -> dict:
    return analyzer.analyze(
        host=host,
        url=url or f"https://{host}/",
        dom=dom,
    )


def test_official_domain_is_allowlisted(analyzer: Tier1Analyzer) -> None:
    result = analyze(analyzer, "momo.vn", make_dom("MoMo - Ví điện tử"))
    assert result["allowlisted"] is True
    assert result["label"] == "BENIGN"
    assert result["score"] <= 10
    assert result["brand_match"]["match_type"] == "official"


def test_official_subdomain_is_allowlisted(analyzer: Tier1Analyzer) -> None:
    result = analyze(analyzer, "www.momo.vn", make_dom("MoMo"))
    assert result["allowlisted"] is True
    assert result["label"] == "BENIGN"


def test_lookalike_domain_is_impostor(analyzer: Tier1Analyzer) -> None:
    result = analyze(
        analyzer,
        "momo-login.xyz",
        make_dom(
            "Nhận thưởng MoMo",
            "Nhập mã OTP và mật khẩu để nhận quà tặng miễn phí. Nhanh tay!",
        ),
    )
    codes = {signal["code"] for signal in result["signals"]}
    assert result["label"] == "IMPOSTOR"
    assert result["score"] >= 50
    assert "BRAND_IN_DOMAIN" in codes
    assert "SUSPICIOUS_TLD" in codes
    assert "CREDENTIAL_KEYWORDS" in codes
    assert result["brand_match"]["brand_id"] == "momo"


def test_leet_typosquat(analyzer: Tier1Analyzer) -> None:
    result = analyze(analyzer, "m0mo.vn", make_dom("MoMo - Xác thực tài khoản"))
    codes = {signal["code"] for signal in result["signals"]}
    assert result["label"] == "IMPOSTOR"
    assert "TYPOSQUAT_LEET" in codes


def test_brand_in_subdomain(analyzer: Tier1Analyzer) -> None:
    result = analyze(analyzer, "momo.evil-example.com", make_dom("MoMo khuyến mãi"))
    codes = {signal["code"] for signal in result["signals"]}
    assert "BRAND_IN_SUBDOMAIN" in codes
    assert result["score"] >= 35


def test_punycode_homograph(analyzer: Tier1Analyzer) -> None:
    host = idna.encode("m\u043em\u043e").decode() + ".vn"
    result = analyze(analyzer, host, make_dom("MoMo"))
    codes = {signal["code"] for signal in result["signals"]}
    assert result["host_features"]["is_punycode"] is True
    assert "PUNYCODE_HOST" in codes
    assert "MIXED_SCRIPT_HOST" in codes
    assert "HOMOGRAPH_BRAND" in codes
    assert result["label"] == "IMPOSTOR"


def test_benign_news_mention_stays_benign(analyzer: Tier1Analyzer) -> None:
    result = analyze(
        analyzer,
        "vnexpress.net",
        make_dom(
            "MoMo triển khai khuyến mãi mới",
            "Ngân hàng và ví điện tử MoMo vừa công bố chương trình ưu đãi.",
        ),
    )
    assert result["label"] == "BENIGN"
    assert result["allowlisted"] is False
    assert result["score"] < 30


def test_generic_site_is_benign(analyzer: Tier1Analyzer) -> None:
    result = analyze(analyzer, "example.com", make_dom("Example Domain", "This domain is for use in examples."))
    assert result["label"] == "BENIGN"
    assert result["score"] == 0
    assert result["brand_match"] is None


def test_ip_literal_host_scores(analyzer: Tier1Analyzer) -> None:
    result = analyze(analyzer, "93.184.216.34", make_dom("MoMo OTP", "Nhập OTP"))
    codes = {signal["code"] for signal in result["signals"]}
    assert "IP_LITERAL_HOST" in codes
    assert result["score"] >= 30


def test_keyword_hits_are_reported(analyzer: Tier1Analyzer) -> None:
    result = analyze(
        analyzer,
        "example.com",
        make_dom("Tin tức", "Nhập mã OTP và mật khẩu để nhận thưởng khẩn cấp."),
    )
    assert result["keyword_hits"]["credential"]
    assert result["keyword_hits"]["reward"]
    assert result["keyword_hits"]["urgency"]
