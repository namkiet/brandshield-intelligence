from __future__ import annotations

from app.services.decision import final_verdict


def make_tier1(*, score: int = 0, allowlisted: bool = False, brand: dict | None = None) -> dict:
    return {
        "score": score,
        "allowlisted": allowlisted,
        "brand_match": brand,
        "signals": [
            {
                "code": "BRAND_IN_DOMAIN",
                "severity": "high",
                "points": score,
                "title": "Tên thương hiệu nằm trong tên miền lạ",
                "detail": "momo-login.xyz không chính chủ.",
            }
        ]
        if score
        else [],
    }


def make_tier2(*, score: int = 0, brand: dict | None = None, available: bool = True) -> dict:
    return {
        "available": available,
        "score": score,
        "brand_match": brand,
    }


def make_tier3(*, score: int = 0, label: str = "BENIGN") -> dict:
    return {
        "available": True,
        "score": score,
        "label": label,
        "model": "calibrated-rules-v1",
        "top_features": [
            {"code": "credential_form", "label": "Form có ô mật khẩu/OTP/thẻ", "points": 12, "value": True}
        ]
        if score
        else [],
    }


BRAND = {
    "brand_id": "momo",
    "display_name": "MoMo",
    "official_domains": ["momo.vn"],
    "match_type": "visual_logo",
    "similarity": 0.87,
}


def test_official_domain_allowlist_wins() -> None:
    verdict = final_verdict(
        make_tier1(score=70, allowlisted=True, brand=BRAND),
        make_tier2(score=98, brand=BRAND),
        make_tier3(score=80, label="IMPOSTOR"),
    )

    assert verdict["label"] == "BENIGN"
    assert verdict["policy"] == "official_domain_allowlist"
    assert verdict["risk_score"] <= 20


def test_visual_match_plus_credential_intent_is_impostor() -> None:
    verdict = final_verdict(
        make_tier1(score=73, brand={"brand_id": "momo", "display_name": "MoMo"}),
        make_tier2(score=92, brand=BRAND),
        make_tier3(score=81, label="IMPOSTOR"),
    )

    assert verdict["label"] == "IMPOSTOR"
    assert verdict["policy"] == "credential_intent_with_brand_match"
    assert verdict["risk_score"] >= 78
    assert verdict["is_preliminary"] is False
    assert verdict["missing_tiers"] == []
    assert verdict["tier_scores"] == {"tier1": 73, "tier2": 92, "tier3": 81}


def test_visual_logo_alone_does_not_convict() -> None:
    verdict = final_verdict(
        make_tier1(score=35, brand={"brand_id": "momo", "display_name": "MoMo"}),
        make_tier2(score=98, brand=BRAND),
        make_tier3(score=10, label="BENIGN"),
    )

    assert verdict["label"] == "ABSTAIN"
    assert verdict["policy"] == "visual_match_needs_context"


def test_missing_tier_marks_verdict_preliminary() -> None:
    verdict = final_verdict(
        make_tier1(score=0),
        make_tier2(score=0, available=False),
        make_tier3(score=0, label="BENIGN"),
    )

    assert verdict["label"] == "BENIGN"
    assert verdict["policy"] == "no_impersonation_signal"
    assert verdict["is_preliminary"] is True
    assert verdict["missing_tiers"] == ["tier2_visual"]


def test_strong_lexical_with_intent_is_impostor_without_visual() -> None:
    verdict = final_verdict(
        make_tier1(score=70, brand={"brand_id": "momo", "display_name": "MoMo"}),
        make_tier2(score=0, available=False),
        make_tier3(score=45, label="ABSTAIN"),
    )

    assert verdict["label"] == "IMPOSTOR"
    assert verdict["policy"] == "strong_lexical_with_intent"
    assert verdict["missing_tiers"] == ["tier2_visual"]


def test_brand_domain_mismatch_plus_credential_intent_is_impostor() -> None:
    tier3 = make_tier3(score=75, label="IMPOSTOR")
    tier3["features"] = {"brand_domain_mismatch": True}
    verdict = final_verdict(
        make_tier1(score=0),
        make_tier2(score=0, available=False),
        tier3,
    )

    assert verdict["label"] == "IMPOSTOR"
    assert verdict["policy"] == "credential_intent_with_brand_match"
    assert verdict["missing_tiers"] == ["tier2_visual"]


def test_text_only_brand_mention_and_tier3_abstain_never_misclassify() -> None:
    # Text-only brand mention + credential form must stay ABSTAIN, not IMPOSTOR
    tier3_imp = make_tier3(score=78, label="IMPOSTOR")
    tier3_imp["features"] = {"brand_in_title": True, "brand_in_text": True, "brand_domain_mismatch": False}
    v1 = final_verdict(
        make_tier1(score=42, brand={"brand_id": "momo", "display_name": "MoMo", "match_type": "brand_in_title"}),
        make_tier2(score=0, available=False),
        tier3_imp,
    )
    assert v1["label"] == "ABSTAIN"

    # Tier 3 ABSTAIN (score 60) must not be silently downgraded to BENIGN
    v2 = final_verdict(
        make_tier1(score=10),
        make_tier2(score=0, available=False),
        make_tier3(score=60, label="ABSTAIN"),
    )
    assert v2["label"] == "ABSTAIN"
    assert v2["risk_score"] >= 45
