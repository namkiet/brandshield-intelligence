"""Train calibrated LightGBM classifier for Tier 3 DOM Intention."""
from __future__ import annotations

import random
import sys
from pathlib import Path

import joblib
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

FEATURE_NAMES = [
    "forms",
    "inputs",
    "password_fields",
    "otp_fields",
    "pin_fields",
    "cccd_fields",
    "card_fields",
    "phone_fields",
    "email_fields",
    "credential_form",
    "external_form_actions",
    "http_form_actions",
    "missing_form_actions",
    "login_keywords",
    "urgency_keywords",
    "reward_keywords",
    "banking_keywords",
    "credential_keywords",
    "brand_in_title",
    "brand_in_text",
    "brand_domain_mismatch",
    "allowlisted",
    "https",
    "tls_valid",
    "tls_error",
    "suspicious_tld",
    "text_length",
    "iframe_count",
    "password_autocomplete_off",
    "cta_urgency",
    "tier1_score",
    "visual_score",
]


def _make_sample(rng: random.Random, kind: str) -> tuple[list[float], int]:
    f = {k: 0 for k in FEATURE_NAMES}
    f["https"] = 1
    f["tls_valid"] = 1
    f["text_length"] = rng.randint(250, 900)

    if kind == "phish_otp":
        f["forms"] = 1
        f["inputs"] = rng.randint(2, 7)
        f["otp_fields"] = 1
        f["phone_fields"] = 1
        f["credential_form"] = 1
        f["external_form_actions"] = rng.choice([0, 1])
        f["urgency_keywords"] = rng.randint(1, 3)
        f["reward_keywords"] = rng.randint(0, 2)
        f["brand_in_title"] = 1
        f["brand_in_text"] = 1
        f["brand_domain_mismatch"] = rng.choice([0, 1])
        f["tier1_score"] = rng.randint(25, 80)
        f["visual_score"] = rng.randint(55, 95)
        f["text_length"] = rng.randint(120, 450)
        label = 1
    elif kind == "phish_pin_cccd":
        f["forms"] = 1
        f["inputs"] = rng.randint(3, 6)
        f["pin_fields"] = rng.choice([0, 1])
        f["cccd_fields"] = rng.choice([0, 1])
        f["card_fields"] = rng.choice([0, 1])
        f["password_fields"] = rng.choice([0, 1])
        f["credential_form"] = 1
        f["external_form_actions"] = 1
        f["banking_keywords"] = rng.randint(1, 3)
        f["credential_keywords"] = rng.randint(1, 2)
        f["brand_domain_mismatch"] = 1
        f["suspicious_tld"] = rng.choice([0, 1])
        f["tier1_score"] = rng.randint(35, 85)
        f["visual_score"] = rng.randint(40, 92)
        label = 1
    elif kind == "news_hard_negative":
        f["forms"] = rng.choice([0, 1])
        f["inputs"] = rng.randint(0, 2)
        f["email_fields"] = rng.choice([0, 1])
        f["brand_in_title"] = 1
        f["brand_in_text"] = 1
        f["reward_keywords"] = rng.randint(0, 2)
        f["text_length"] = rng.randint(1200, 4500)
        f["tier1_score"] = rng.randint(10, 35)
        f["visual_score"] = rng.randint(35, 85)
        label = 0
    elif kind == "merchant_benign":
        f["forms"] = 1
        f["inputs"] = rng.randint(1, 3)
        f["phone_fields"] = rng.choice([0, 1])
        f["email_fields"] = rng.choice([0, 1])
        f["brand_in_text"] = rng.choice([0, 1])
        f["text_length"] = rng.randint(400, 1500)
        f["tier1_score"] = rng.randint(0, 18)
        f["visual_score"] = rng.randint(0, 65)
        label = 0
    else:  # allowlisted_official
        f["forms"] = rng.choice([0, 1])
        f["inputs"] = rng.randint(0, 3)
        f["password_fields"] = rng.choice([0, 1])
        f["allowlisted"] = 1
        f["brand_in_title"] = 1
        f["brand_in_text"] = 1
        f["tier1_score"] = rng.randint(0, 10)
        f["visual_score"] = rng.randint(70, 95)
        label = 0

    return [float(f[name]) for name in FEATURE_NAMES], label


def main() -> None:
    rng = random.Random(42)
    X: list[list[float]] = []
    y: list[int] = []
    kinds = ["phish_otp", "phish_pin_cccd", "news_hard_negative", "merchant_benign", "allowlisted_official"]
    for _ in range(250):
        kind = rng.choice(kinds)
        vec, label = _make_sample(rng, kind)
        X.append(vec)
        y.append(label)

    base = LGBMClassifier(
        n_estimators=60,
        max_depth=4,
        learning_rate=0.08,
        num_leaves=15,
        random_state=42,
        verbose=-1,
    )
    calibrated = CalibratedClassifierCV(base, cv=5, method="sigmoid")
    calibrated.fit(np.array(X), np.array(y))

    out_path = BACKEND_DIR / "app" / "data" / "tier3_lgbm.joblib"
    joblib.dump({"model": calibrated, "feature_names": FEATURE_NAMES}, out_path)
    print(f"Saved calibrated LightGBM model to {out_path} ({len(X)} samples)")


if __name__ == "__main__":
    main()
