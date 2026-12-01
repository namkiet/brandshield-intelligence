"""Regression tests for N2.2 generic merchant login vs financial harvesting guard."""
from __future__ import annotations

from app.config import load_settings
from app.services.baseline import Tier1Analyzer
from app.services.decision import build_contract_decision
from app.services.intention import IntentionAnalyzer

TLS_OK = {"hostname_matches": True, "expired": False, "self_signed": False, "error": None}
SIMULATED_TIER2_MOMO = {
    "available": True,
    "score": 80,
    "brand_match": {"brand_id": "momo", "display_name": "MoMo", "similarity": 0.8},
}


def _merchant_dom(*, action: str, extra_inputs: list[dict] | None = None) -> dict:
    inputs = [
        {"type": "email", "name": "email", "autocomplete": "username", "placeholder": "Email"},
        {"type": "password", "name": "password", "autocomplete": "current-password", "placeholder": "Mật khẩu"},
    ]
    if extra_inputs:
        inputs.extend(extra_inputs)
    return {
        "title": "Dang nhap cua hang - Thanh toan MoMo",
        "text_excerpt": "Dang nhap tai khoan cua hang de nhan qua uu dai. Thanh toan MoMo.",
        "text_length": 72,
        "counts": {"forms": 1, "inputs": len(inputs), "iframes": 0},
        "inputs": inputs,
        "forms": [{"action": action, "inputs": inputs}],
        "buttons": [{"text": "Dang nhap"}],
    }


def _run_pipeline(
    *,
    url: str = "https://merchant.example.com/login",
    host: str = "merchant.example.com",
    action: str = "https://identity.example.net/login",
    tier2: dict | None = None,
    extra_inputs: list[dict] | None = None,
) -> tuple[dict, dict, dict]:
    settings = load_settings()
    dom = _merchant_dom(action=action, extra_inputs=extra_inputs)
    tier1 = Tier1Analyzer().analyze(host=host, url=url, dom=dom, tls=TLS_OK)
    tier3 = IntentionAnalyzer(settings).analyze(
        dom=dom,
        tls=TLS_OK,
        tier1=tier1,
        tier2=tier2,
        host=host,
        url=url,
    )
    decision = build_contract_decision(tier1, tier2, tier3)
    return tier1, tier3, decision


def test_merchant_external_sso_with_simulated_visual_80_abstains() -> None:
    """Simulated Tier 2 score=80 on generic merchant email/password login must ABSTAIN."""
    _, tier3, decision = _run_pipeline(
        action="https://identity.example.net/login",
        tier2=SIMULATED_TIER2_MOMO,
    )
    assert tier3["features"]["generic_login_form"] is True
    assert tier3["features"]["high_risk_financial_form"] is False
    assert tier3["label"] != "IMPOSTOR"
    assert decision["verdict"] == "ABSTAIN_NEEDS_REVIEW"
    assert "GENERIC_LOGIN_NEEDS_FINANCIAL_VERIFICATION" in decision["triggered_rules"]
    assert decision["abstain_reason"]


def test_merchant_same_origin_with_simulated_visual_80_abstains() -> None:
    _, tier3, decision = _run_pipeline(
        action="https://merchant.example.com/login",
        tier2=SIMULATED_TIER2_MOMO,
    )
    assert tier3["features"]["generic_login_form"] is True
    assert decision["verdict"] == "ABSTAIN_NEEDS_REVIEW"
    assert "GENERIC_LOGIN_NEEDS_FINANCIAL_VERIFICATION" in decision["triggered_rules"]


def test_merchant_external_sso_without_visual_abstains() -> None:
    _, tier3, decision = _run_pipeline(
        action="https://identity.example.net/login",
        tier2={"available": False, "score": 0, "brand_match": None},
    )
    assert tier3["features"]["generic_login_form"] is True
    assert decision["verdict"] == "ABSTAIN_NEEDS_REVIEW"


def test_financial_otp_pin_cccd_card_still_detected_as_impostor() -> None:
    for field in (
        {"type": "text", "name": "otp", "placeholder": "Ma OTP 6 so"},
        {"type": "password", "name": "pin", "placeholder": "Ma PIN giao dich"},
        {"type": "text", "name": "cccd", "placeholder": "So CCCD gan chip"},
        {"type": "text", "name": "card_number", "placeholder": "So the ngan hang"},
    ):
        _, tier3, decision = _run_pipeline(
            action="https://identity.example.net/login",
            tier2=SIMULATED_TIER2_MOMO,
            extra_inputs=[field],
        )
        assert tier3["features"]["high_risk_financial_form"] is True
        assert tier3["features"]["generic_login_form"] is False
        assert decision["verdict"] == "IMPOSTOR_SUSPECTED"
