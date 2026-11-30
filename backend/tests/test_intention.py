from __future__ import annotations

from app.config import load_settings
from app.services.intention import IntentionAnalyzer


def make_dom(*, password: bool = False, otp: bool = False, external_action: bool = False) -> dict:
    inputs = []
    if password:
        inputs.append(
            {
                "type": "password",
                "name": "password",
                "placeholder": "Mật khẩu",
                "autocomplete": "off",
            }
        )
    if otp:
        inputs.append(
            {
                "type": "text",
                "name": "otp",
                "placeholder": "Mã OTP",
                "autocomplete": "",
            }
        )
    forms = []
    if inputs:
        forms.append(
            {
                "action": "https://evil.example/collect" if external_action else "https://momo-login.xyz/login",
                "method": "post",
                "inputs": inputs,
            }
        )
    return {
        "title": "Nhận thưởng MoMo",
        "text_excerpt": "Nhập OTP để nhận quà tặng. Nhanh tay kẻo hết hạn.",
        "text_length": 58,
        "counts": {
            "forms": len(forms),
            "inputs": len(inputs),
            "password_fields": int(password),
            "otp_like_fields": int(otp),
            "iframes": 0,
        },
        "inputs": inputs,
        "forms": forms,
        "buttons": [{"tag": "button", "text": "Nhận thưởng ngay"}],
    }


def make_tier1(*, allowlisted: bool = False, score: int = 0) -> dict:
    return {
        "score": score,
        "allowlisted": allowlisted,
        "brand_match": {"brand_id": "momo", "display_name": "MoMo"},
        "signals": [],
        "keyword_hits": {
            "credential": ["otp"],
            "urgency": ["nhanh tay"],
            "reward": ["nhận thưởng"],
            "banking": [],
            "brand": ["momo"],
        },
        "host_features": {"tld": "xyz"},
    }


def test_credential_form_scores_impostor_zone() -> None:
    analyzer = IntentionAnalyzer(load_settings())
    result = analyzer.analyze(
        dom=make_dom(password=True, otp=True, external_action=True),
        tls={"hostname_matches": True, "expired": False, "self_signed": False, "error": None},
        tier1=make_tier1(score=35),
        tier2={"score": 90, "brand_match": {"brand_id": "momo"}},
        host="momo-login.xyz",
        url="https://momo-login.xyz/login",
    )

    assert result["available"] is True
    assert result["score"] >= 65
    assert result["label"] == "IMPOSTOR"
    assert result["features"]["credential_form"] is True
    assert result["features"]["external_form_actions"] == 1
    assert result["top_features"][0]["points"] > 0


def test_phone_plus_split_otp_form_hits_impostor_zone() -> None:
    analyzer = IntentionAnalyzer(load_settings())
    otp_inputs = [
        {
            "type": "text",
            "name": "",
            "placeholder": "",
            "autocomplete": "",
            "aria_label": f"OTP {index}",
            "maxlength": 1,
        }
        for index in range(1, 7)
    ]
    phone = {
        "type": "tel",
        "name": "phone",
        "placeholder": "09xx xxx xxx",
        "autocomplete": "off",
    }
    inputs = [phone, *otp_inputs]
    dom = {
        "title": "Chương trình tri ân hội viên",
        "text_excerpt": "Nhập số điện thoại và mã OTP để nhận thưởng.",
        "text_length": 52,
        "counts": {
            "forms": 1,
            "inputs": len(inputs),
            "password_fields": 0,
            "otp_like_fields": len(otp_inputs),
            "iframes": 0,
        },
        "inputs": inputs,
        "forms": [
            {
                "action": "https://momo-login.xyz/claim",
                "method": "post",
                "inputs": inputs,
            }
        ],
        "buttons": [{"tag": "button", "text": "Xác nhận nhận thưởng ngay"}],
    }

    result = analyzer.analyze(
        dom=dom,
        tls={"hostname_matches": True, "expired": False, "self_signed": False, "error": None},
        tier1=make_tier1(score=20),
        tier2={"score": 40, "brand_match": {"brand_id": "momo"}},
        host="momo-login.xyz",
        url="https://momo-login.xyz/claim",
    )

    assert result["features"]["credential_form"] is True
    assert result["features"]["credential_combo"] is True
    assert result["features"]["otp_fields"] == 6
    assert result["score"] >= 65
    assert result["label"] == "IMPOSTOR"


def test_allowlist_cannot_produce_negative_score() -> None:
    analyzer = IntentionAnalyzer(load_settings())
    result = analyzer.analyze(
        dom=make_dom(),
        tls={"hostname_matches": True, "expired": False, "self_signed": False, "error": None},
        tier1=make_tier1(allowlisted=True, score=0),
        tier2={"score": 98, "brand_match": {"brand_id": "momo"}},
        host="momo.vn",
        url="https://momo.vn/",
    )

    assert result["score"] == 0
    assert result["label"] == "BENIGN"
    assert 0 <= result["probability"] <= 1


def test_benign_page_stays_benign() -> None:
    analyzer = IntentionAnalyzer(load_settings())
    result = analyzer.analyze(
        dom={
            "title": "Example Domain",
            "text_excerpt": "Example Domain. This domain is for use in examples.",
            "text_length": 52,
            "counts": {"forms": 0, "inputs": 0, "password_fields": 0, "otp_like_fields": 0, "iframes": 0},
            "inputs": [],
            "forms": [],
            "buttons": [],
        },
        tls=None,
        tier1={
            "score": 0,
            "allowlisted": False,
            "brand_match": None,
            "signals": [],
            "keyword_hits": {},
            "host_features": {"tld": "com"},
        },
        tier2={"score": 0, "brand_match": None},
        host="example.com",
        url="https://example.com/",
    )

    assert result["score"] < 35
    assert result["label"] == "BENIGN"
