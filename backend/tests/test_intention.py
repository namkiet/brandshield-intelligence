from __future__ import annotations

import importlib.util
from pathlib import Path

from app.config import load_settings
from app.schemas import BoundingBox
from app.services.intention import IntentionAnalyzer

_TLS_OK = {"hostname_matches": True, "expired": False, "self_signed": False, "error": None}
_NO_TIER2 = {"available": False, "score": 0, "brand_match": None}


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


def _training_module():
    path = Path(__file__).resolve().parent.parent / "scripts" / "train_tier3_lgbm.py"
    spec = importlib.util.spec_from_file_location("train_tier3_lgbm", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_training_parser_emits_same_text_key_as_live_analyzer() -> None:
    """Regression: real LNU samples were trained with no body text (text_snippet vs text_excerpt)."""
    training = _training_module()
    dom = training._html_to_dom(
        "<html><head><title>Xac minh</title></head>"
        "<body>Nhap ma OTP khan cap de xac minh tai khoan</body></html>"
    )
    assert "text_excerpt" in dom
    assert "OTP" in dom["text_excerpt"]

    result = IntentionAnalyzer(load_settings()).analyze(
        dom=dom,
        tls=_TLS_OK,
        tier1=make_tier1(score=0),
        tier2=_NO_TIER2,
        host="x.example",
        url="https://x.example/",
    )
    # These were always 0 for real training samples before the key fix.
    assert result["features"]["login_keywords"] >= 1
    assert result["features"]["urgency_keywords"] >= 1


class _AlwaysBenignModel:
    def predict_proba(self, _vector):
        return [[0.9, 0.1]]


def _hard_financial_dom() -> dict:
    dom = make_dom(otp=True, external_action=True)
    dom["inputs"].extend(
        [
            {"type": "text", "name": "cccd", "placeholder": "So CCCD", "autocomplete": ""},
            {"type": "text", "name": "card", "placeholder": "So the ngan hang", "autocomplete": ""},
        ]
    )
    dom["forms"][0]["inputs"] = dom["inputs"]
    return dom


def test_low_model_score_cannot_downgrade_otp_cccd_card_to_benign() -> None:
    analyzer = IntentionAnalyzer(load_settings())
    analyzer._model = _AlwaysBenignModel()
    analyzer._feature_names = ["otp_fields", "cccd_fields", "card_fields"]

    result = analyzer.analyze(
        dom=_hard_financial_dom(),
        tls=_TLS_OK,
        tier1=make_tier1(score=0),
        tier2=_NO_TIER2,
        host="secure-login.example.com",
        url="https://secure-login.example.com/verify",
    )

    assert result["features"]["high_risk_financial_form"] is True
    assert result["label"] != "BENIGN"
    assert result["score"] >= 35


def test_committed_model_does_not_mark_hard_financial_page_benign_without_tier2() -> None:
    result = IntentionAnalyzer(load_settings()).analyze(
        dom=_hard_financial_dom(),
        tls=_TLS_OK,
        tier1=make_tier1(score=10),
        tier2=_NO_TIER2,
        host="secure-login.example.com",
        url="https://secure-login.example.com/verify",
    )

    assert result["label"] != "BENIGN"


def test_biometric_camera_button_emits_valid_bbox() -> None:
    dom = make_dom()
    dom["buttons"] = [
        {"tag": "button", "text": "Mở Camera xác thực khuôn mặt", "bbox": [0.3, 0.6, 0.4, 0.12]}
    ]

    result = IntentionAnalyzer(load_settings()).analyze(
        dom=dom,
        tls=_TLS_OK,
        tier1=make_tier1(score=0),
        tier2=_NO_TIER2,
        host="lienket-nganhang.example",
        url="https://lienket-nganhang.example/ekyc",
    )

    bbox = result["biometric_bbox"]
    assert bbox is not None
    assert bbox["label"] == "BIOMETRIC CAMERA"
    assert bbox["confidence"] == 0.9
    assert bbox["x"] == 0.3 and bbox["y"] == 0.6
    assert bbox["w"] == 0.4 and bbox["h"] == 0.12
    BoundingBox(**bbox)  # API schema contract
