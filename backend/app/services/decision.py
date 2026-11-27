from __future__ import annotations

_VERDICT_MAP = {
    "IMPOSTOR": "IMPOSTOR_SUSPECTED",
    "ABSTAIN": "ABSTAIN_NEEDS_REVIEW",
    "BENIGN": "BENIGN",
}


def map_verdict(label: str) -> str:
    return _VERDICT_MAP.get(label, "ABSTAIN_NEEDS_REVIEW")


def build_decision(tier1: dict, tier3_intention: dict | None = None) -> dict:
    """Build contract-compliant Decision from Tier 1 (+ preliminary Tier 3 DOM cues).

    Tier 2 (Visual ONNX) and Tier 3 (Calibrated LightGBM) will plug into this
    in N2.1 and N2.2.
    """
    raw_score = float(tier1.get("score", 0))
    prob = round(min(max(raw_score / 100.0, 0.0), 1.0), 3)
    verdict = map_verdict(tier1.get("label", "BENIGN"))

    triggered_rules = [
        sig["code"].upper()
        for sig in tier1.get("signals", [])
        if sig.get("severity") in {"high", "medium"}
    ]

    if tier1.get("allowlisted"):
        return {
            "verdict": "BENIGN",
            "risk_score": 0.0,
            "calibrated_prob": 0.0,
            "confidence": 0.99,
            "abstain_reason": None,
            "triggered_rules": ["ALLOWLISTED_OFFICIAL_DOMAIN"],
        }

    # If Tier 1 is ambiguous (ABSTAIN) or has credential harvesting signals without
    # strong lexical match, keep in ABSTAIN_NEEDS_REVIEW until Tier 2/3 are wired.
    abstain_reason = None
    if verdict == "ABSTAIN_NEEDS_REVIEW":
        abstain_reason = (
            f"Xác suất sơ bộ ({prob:.2f}) nằm trong vùng bất định [0.30, 0.50] "
            "hoặc chưa có tín hiệu thị giác (Tier 2) và phân loại form (Tier 3)."
        )
        if "ABSTAIN_UNCERTAIN_PROBABILITY_BAND" not in triggered_rules:
            triggered_rules.append("ABSTAIN_UNCERTAIN_PROBABILITY_BAND")

    confidence = round(prob if verdict == "IMPOSTOR_SUSPECTED" else (1.0 - prob if verdict == "BENIGN" else 0.5), 3)

    return {
        "verdict": verdict,
        "risk_score": round(raw_score, 1),
        "calibrated_prob": prob,
        "confidence": confidence,
        "abstain_reason": abstain_reason,
        "triggered_rules": triggered_rules,
    }
