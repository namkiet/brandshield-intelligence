from __future__ import annotations

_VERDICT_MAP = {
    "IMPOSTOR": "IMPOSTOR_SUSPECTED",
    "ABSTAIN": "ABSTAIN_NEEDS_REVIEW",
    "BENIGN": "BENIGN",
}


def map_verdict(label: str) -> str:
    return _VERDICT_MAP.get(label, "ABSTAIN_NEEDS_REVIEW")


def _top_tier1_reasons(tier1: dict, limit: int = 3) -> list[str]:
    ranked = sorted(
        (signal for signal in tier1.get("signals", []) if signal.get("points", 0) > 0),
        key=lambda signal: signal.get("points", 0),
        reverse=True,
    )
    reasons: list[str] = []
    for signal in ranked[:limit]:
        title = signal.get("title", "")
        detail = signal.get("detail", "")
        reasons.append(f"{title}: {detail}" if detail else title)
    return reasons


def _tier3_reasons(tier3: dict, limit: int = 3) -> list[str]:
    reasons: list[str] = []
    for item in (tier3.get("top_features") or [])[:limit]:
        if item.get("points", 0) <= 0:
            continue
        value = item.get("value")
        suffix = f" (giá trị: {value})" if isinstance(value, (int, float)) else ""
        reasons.append(f"{item.get('label', item.get('code', 'Tín hiệu'))}{suffix}")
    return reasons


def final_verdict(tier1: dict, tier2: dict | None, tier3: dict | None) -> dict:
    """Combine Tier 1 lexical, Tier 2 visual, and Tier 3 intention signals."""
    tier2 = tier2 or {}
    tier3 = tier3 or {}

    t1_score = int(tier1.get("score", 0))
    t2_score = int(tier2.get("score", 0))
    t3_score = int(tier3.get("score", 0))
    allowlisted = bool(tier1.get("allowlisted"))
    tier1_brand = tier1.get("brand_match") or {}
    visual_brand = tier2.get("brand_match") or {}
    tier3_features = tier3.get("features") or {}
    is_domain_tier1_brand = bool(tier1_brand) and tier1_brand.get("match_type") not in {
        "brand_in_path",
        "brand_in_title",
        "brand_in_text",
    }
    has_brand_signal = bool(
        is_domain_tier1_brand
        or visual_brand
        or tier3_features.get("brand_domain_mismatch")
    )
    tier2_available = bool(tier2.get("available"))
    tier3_available = bool(tier3.get("available", bool(tier3)))
    tier3_label = (tier3.get("label") or "ABSTAIN") if tier3_available else "UNKNOWN"
    high_risk_financial = bool(
        tier3_features.get("high_risk_financial_form")
        or int(tier3_features.get("otp_fields") or 0) > 0
        or int(tier3_features.get("pin_fields") or 0) > 0
        or int(tier3_features.get("cccd_fields") or 0) > 0
        or int(tier3_features.get("card_fields") or 0) > 0
    )
    generic_login_only = bool(tier3_features.get("generic_login_form")) and not high_risk_financial

    risk = round(0.25 * t1_score + 0.30 * t2_score + 0.45 * t3_score)
    label = "IMPOSTOR" if risk >= 65 else "ABSTAIN" if risk >= 35 else "BENIGN"
    policy = "weighted_blend_v1"

    if allowlisted:
        label = "BENIGN"
        risk = min(risk, 20)
        policy = "official_domain_allowlist"
    elif (
        generic_login_only
        and not is_domain_tier1_brand
        and not tier3_features.get("brand_domain_mismatch")
        and t1_score < 65
    ):
        label = "ABSTAIN"
        risk = min(max(risk, 45), 64)
        policy = "generic_login_needs_financial_verification"
    elif tier3_label == "IMPOSTOR" and has_brand_signal:
        label = "IMPOSTOR"
        risk = max(risk, 78)
        policy = "credential_intent_with_brand_match"
    elif tier3_label == "IMPOSTOR":
        label = "ABSTAIN"
        risk = max(risk, min(64, t3_score))
        policy = "credential_intent_needs_brand_verification"
    elif visual_brand and t2_score >= 60 and tier3_label != "BENIGN":
        label = "ABSTAIN"
        risk = max(risk, 55)
        policy = "visual_match_needs_credential_intent"
    elif t1_score >= 65 and tier3_label != "BENIGN" and has_brand_signal:
        label = "IMPOSTOR"
        risk = max(risk, 68)
        policy = "strong_lexical_with_intent"
    elif t1_score >= 65 and tier3_label != "BENIGN":
        label = "ABSTAIN"
        risk = max(risk, 55)
        policy = "strong_lexical_needs_brand_verification"
    elif visual_brand and t1_score >= 50:
        label = "ABSTAIN"
        risk = max(risk, 50)
        policy = "brand_mismatch_needs_intent"
    elif visual_brand and t2_score >= 60:
        label = "ABSTAIN"
        risk = max(risk, 45)
        policy = "visual_match_needs_context"
    elif tier3_label == "ABSTAIN" and t3_score >= 50:
        label = "ABSTAIN"
        risk = max(risk, 45)
        policy = "intention_abstain_needs_review"
    elif t1_score >= 50:
        label = "ABSTAIN"
        risk = max(risk, 40)
        policy = "lexical_signal_needs_context"
    elif tier3_label == "BENIGN" and t2_score < 60 and t1_score < 50:
        label = "BENIGN"
        risk = min(risk, 30)
        policy = "no_impersonation_signal"

    if label == "IMPOSTOR":
        confidence = min(0.97, 0.62 + max(0, risk - 65) / 100 + t3_score / 1000)
    elif label == "BENIGN":
        confidence = min(0.95, 0.62 + max(0, 35 - risk) / 100)
    else:
        confidence = 0.5

    reasons: list[str] = []
    if policy == "generic_login_needs_financial_verification":
        reasons.append(
            "Biểu mẫu đăng nhập thông thường (email/mật khẩu), chưa có ô OTP/PIN/CCCD/thẻ — "
            "kích hoạt cổng ABSTAIN để tránh cảnh báo sai cửa hàng."
        )
    if visual_brand:
        display_name = visual_brand.get("display_name", visual_brand.get("brand_id", "?"))
        reasons.append(
            f"Logo khớp {display_name} qua SigLIP 2 "
            f"(similarity {visual_brand.get('similarity')}, score {t2_score}/100)"
            + (" trên domain chính chủ." if allowlisted else " nhưng domain không chính chủ.")
        )
    if tier3.get("score") is not None and tier3_available and tier3_label != "BENIGN":
        reasons.append(
            f"Ý định thu thập thông tin đăng nhập: {tier3.get('label')} "
            f"({t3_score}/100, model {tier3.get('model', 'n/a')})."
        )
        reasons.extend(_tier3_reasons(tier3, limit=3))
    reasons.extend(_top_tier1_reasons(tier1, limit=2))
    if not reasons:
        reasons = [
            "Chưa phát hiện dấu hiệu giả mạo thương hiệu ở cả ba tầng. "
            "Kết quả chỉ có giá trị tại thời điểm quét."
        ]

    missing_tiers: list[str] = []
    if not tier2_available:
        missing_tiers.append("tier2_visual")
    if not tier3_available:
        missing_tiers.append("tier3_intention")

    return {
        "label": label,
        "risk_score": int(max(0, min(100, risk))),
        "confidence": round(confidence, 3),
        "is_preliminary": bool(missing_tiers),
        "policy": policy,
        "reasons": reasons[:6],
        "missing_tiers": missing_tiers,
        "tier_scores": {"tier1": t1_score, "tier2": t2_score, "tier3": t3_score},
        "brand_match": visual_brand or tier1_brand or None,
    }


def build_contract_decision(
    tier1: dict,
    tier2: dict | None = None,
    tier3: dict | None = None,
) -> dict:
    """Map 3-tier `final_verdict` output to `shared/API_CONTRACT.md` Decision."""
    fv = final_verdict(tier1, tier2, tier3)
    verdict = map_verdict(fv["label"])
    risk_score = round(float(fv["risk_score"]), 1)
    calibrated_prob = round(min(max(risk_score / 100.0, 0.0), 1.0), 3)

    triggered_rules: list[str] = [fv["policy"].upper()]
    if not tier1.get("allowlisted") and verdict != "BENIGN":
        for sig in tier1.get("signals", []):
            if sig.get("severity") in {"high", "medium"}:
                code = sig["code"].upper()
                if code not in triggered_rules:
                    triggered_rules.append(code)
        if (tier2 or {}).get("brand_match"):
            triggered_rules.append("VISUAL_BRAND_DOMAIN_MISMATCH")
        if (tier3 or {}).get("label") == "IMPOSTOR":
            triggered_rules.append("CREDENTIAL_HARVESTING_INTENT")

    abstain_reason = None
    if verdict == "ABSTAIN_NEEDS_REVIEW":
        if fv["policy"] == "generic_login_needs_financial_verification" and fv.get("reasons"):
            abstain_reason = f"{fv['reasons'][0]} (policy={fv['policy']})."
        else:
            abstain_reason = (
                f"Xác suất hiệu chỉnh ({calibrated_prob:.2f}) hoặc tín hiệu đa tầng chưa đủ chắc chắn "
                f"(policy={fv['policy']})."
            )

    return {
        "verdict": verdict,
        "risk_score": risk_score,
        "calibrated_prob": calibrated_prob,
        "confidence": fv["confidence"],
        "abstain_reason": abstain_reason,
        "triggered_rules": triggered_rules[:10],
    }
