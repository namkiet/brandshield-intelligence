from __future__ import annotations

_VERDICT_MAP = {
    "IMPOSTOR": "IMPOSTOR_SUSPECTED",
    "ABSTAIN": "ABSTAIN_NEEDS_REVIEW",
    "BENIGN": "BENIGN",
}


def map_verdict(label: str) -> str:
    return _VERDICT_MAP.get(label, "ABSTAIN_NEEDS_REVIEW")


_DOMAIN_MATCH_TYPES = {
    "homograph",
    "exact_brand_other_tld",
    "typosquat",
    "brand_in_domain",
    "brand_in_subdomain",
}
_DOMAIN_SIGNAL_CODES = {
    "HOMOGRAPH_BRAND",
    "EXACT_BRAND_OTHER_TLD",
    "TYPOSQUAT_LEET",
    "TYPOSQUAT_HIGH",
    "TYPOSQUAT_MEDIUM",
    "BRAND_IN_DOMAIN",
    "BRAND_IN_SUBDOMAIN",
    "SUSPICIOUS_TLD",
    "IP_LITERAL_HOST",
    "PUNYCODE_HOST",
    "MIXED_SCRIPT_HOST",
}


def build_decision(tier1: dict, tier3_intention: dict | None = None) -> dict:
    """Build contract-compliant Decision from Tier 1 + preliminary Tier 3 DOM cues.

    Tier 2 (Visual ONNX) and Tier 3 (Calibrated LightGBM) will plug into this
    in N2.1 and N2.2.
    """
    if tier1.get("allowlisted"):
        return {
            "verdict": "BENIGN",
            "risk_score": 0.0,
            "calibrated_prob": 0.0,
            "confidence": 0.99,
            "abstain_reason": None,
            "triggered_rules": ["ALLOWLISTED_OFFICIAL_DOMAIN"],
        }

    raw_score = float(tier1.get("score", 0))
    triggered_rules = [
        sig["code"].upper()
        for sig in tier1.get("signals", [])
        if sig.get("severity") in {"high", "medium"}
    ]

    t3 = tier3_intention or {}
    has_form = bool(t3.get("has_credential_form"))
    sensitive_fields = set(t3.get("sensitive_fields") or [])
    external_action = bool(t3.get("external_form_action"))
    intention_score = float(t3.get("intention_score", 0.0))

    brand_match = tier1.get("brand_match") or {}
    has_domain_cue = (
        brand_match.get("match_type") in _DOMAIN_MATCH_TYPES
        or any(code in _DOMAIN_SIGNAL_CODES for code in triggered_rules)
    )
    has_high_risk_field = bool(
        sensitive_fields & {"otp_6_digits", "pin_6_digits", "cccd"}
    )

    if has_form or intention_score >= 0.5:
        if has_high_risk_field:
            if "CREDENTIAL_HARVESTING_OTP_FORM" not in triggered_rules:
                triggered_rules.append("CREDENTIAL_HARVESTING_OTP_FORM")
        elif has_domain_cue or external_action:
            if "CREDENTIAL_HARVESTING_FORM" not in triggered_rules:
                triggered_rules.append("CREDENTIAL_HARVESTING_FORM")

        if has_high_risk_field and (has_domain_cue or external_action):
            raw_score = max(raw_score + 45.0, 75.0)
        elif has_high_risk_field:
            raw_score = min(max(raw_score + 20.0, 40.0), 49.0)
        elif has_domain_cue or external_action:
            raw_score = max(raw_score + 20.0, 35.0)

    raw_score = min(raw_score, 100.0)
    prob = round(min(max(raw_score / 100.0, 0.0), 1.0), 3)

    if raw_score >= 50.0:
        verdict = "IMPOSTOR_SUSPECTED"
    elif raw_score >= 30.0:
        verdict = "ABSTAIN_NEEDS_REVIEW"
    else:
        verdict = "BENIGN"

    abstain_reason = None
    if verdict == "ABSTAIN_NEEDS_REVIEW":
        abstain_reason = (
            f"Xác suất sơ bộ ({prob:.2f}) nằm trong vùng bất định [0.30, 0.50] "
            "hoặc chưa có tín hiệu thị giác (Tier 2) và phân loại form (Tier 3)."
        )
        if "ABSTAIN_UNCERTAIN_PROBABILITY_BAND" not in triggered_rules:
            triggered_rules.append("ABSTAIN_UNCERTAIN_PROBABILITY_BAND")

    confidence = round(
        prob
        if verdict == "IMPOSTOR_SUSPECTED"
        else (1.0 - prob if verdict == "BENIGN" else 0.5),
        3,
    )

    return {
        "verdict": verdict,
        "risk_score": round(raw_score, 1),
        "calibrated_prob": prob,
        "confidence": confidence,
        "abstain_reason": abstain_reason,
        "triggered_rules": triggered_rules,
    }
