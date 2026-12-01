"""Train calibrated LightGBM classifier for Tier 3 DOM Intention.

Combines real LNU-Phish-Snippet HTML records (when present locally) with
Vietnamese fintech/phishing scenarios so the model handles both real-world
phishing DOMs and Vietnamese OTP/PIN/CCCD lures without false positives.
"""
from __future__ import annotations

import json
import random
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import numpy as np
from lightgbm import LGBMClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import load_settings  # noqa: E402
from app.services.baseline import Tier1Analyzer  # noqa: E402
from app.services.intention import IntentionAnalyzer  # noqa: E402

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


class _DomHtmlParser(HTMLParser):
    """Lightweight HTML -> DOM-dict parser matching dom_extract.js keys."""

    def __init__(self) -> None:
        super().__init__()
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.forms: list[dict] = []
        self.inputs: list[dict] = []
        self.buttons: list[dict] = []
        self.iframes = 0
        self._in_title = False
        self._skip_depth = 0
        self._in_button = False
        self._btn_text: list[str] = []
        self._form_stack: list[dict] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr = {k.lower(): (v or "") for k, v in attrs}
        if t in ("script", "style", "noscript", "svg"):
            self._skip_depth += 1
            return
        if t == "title":
            self._in_title = True
        elif t == "iframe":
            self.iframes += 1
        elif t == "form":
            form = {"action": attr.get("action", ""), "method": attr.get("method", "get"), "inputs": []}
            self.forms.append(form)
            self._form_stack.append(form)
        elif t in ("input", "select", "textarea"):
            item = {
                "tag": t,
                "type": attr.get("type", "text" if t == "input" else t),
                "id": attr.get("id", ""),
                "name": attr.get("name", ""),
                "placeholder": attr.get("placeholder", ""),
                "autocomplete": attr.get("autocomplete", ""),
                "aria_label": attr.get("aria-label", ""),
            }
            if item["type"].lower() != "hidden":
                self.inputs.append(item)
                if self._form_stack:
                    self._form_stack[-1]["inputs"].append(item)
            if item["type"].lower() in ("submit", "button"):
                self.buttons.append({"tag": t, "text": attr.get("value", "")})
        elif t == "button":
            self._in_button = True
            self._btn_text = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if t == "title":
            self._in_title = False
        elif t == "form" and self._form_stack:
            self._form_stack.pop()
        elif t == "button" and self._in_button:
            self._in_button = False
            self.buttons.append({"tag": "button", "text": " ".join(self._btn_text).strip()})

    def handle_data(self, data: str) -> None:
        if self._skip_depth > 0:
            return
        s = data.strip()
        if not s:
            return
        if self._in_title:
            self.title_parts.append(s)
        if self._in_button:
            self._btn_text.append(s)
        self.text_parts.append(s)


def _html_to_dom(html: str) -> dict:
    parser = _DomHtmlParser()
    try:
        parser.feed(html[:250_000])
    except Exception:  # noqa: BLE001
        pass
    text = re.sub(r"\s+", " ", " ".join(parser.text_parts)).strip()
    return {
        "title": " ".join(parser.title_parts).strip()[:300],
        # Keep both keys: analyzers read `text_excerpt` (same as dom_extract.js),
        # while older feature dumps used `text_snippet`.
        "text_excerpt": text[:12000],
        "text_snippet": text[:12000],
        "text_length": len(text),
        "forms": parser.forms[:20],
        "inputs": parser.inputs[:50],
        "buttons": parser.buttons[:30],
        "counts": {"iframes": parser.iframes},
    }


def _load_lnu_phish_samples() -> tuple[list[list[float]], list[int]]:
    extracted_dir = BACKEND_DIR / "local_artifacts_lnu_phish" / "local_artifacts" / "lnu_phish" / "extracted" / "snippet"
    if not extracted_dir.exists():
        return [], []

    settings = load_settings()
    tier1_analyzer = Tier1Analyzer()
    intention_analyzer = IntentionAnalyzer(settings)

    json_paths = [
        extracted_dir / "legit" / "alexa_top" / "alexa_top.json",
        extracted_dir / "legit" / "alexa_medium" / "alexa_medium.json",
        extracted_dir / "legit" / "alexa_bottom" / "alexa_bottom.json",
        extracted_dir / "phishing" / "openPhish" / "openPhish.json",
        extracted_dir / "phishing" / "phishTank" / "phishTank.json",
    ]

    X_real: list[list[float]] = []
    y_real: list[int] = []
    for jp in json_paths:
        if not jp.exists():
            continue
        records = json.loads(jp.read_text(encoding="utf-8", errors="ignore"))
        for rec in records:
            html = rec.get("HTML") or ""
            url = rec.get("URL") or ""
            raw_label = str(rec.get("label") or "").lower()
            if raw_label not in ("ben", "mal") or not url:
                continue
            label = 1 if raw_label == "mal" else 0
            host = (urlsplit(url).hostname or "").lower().rstrip(".")
            dom = _html_to_dom(html)
            tier1 = tier1_analyzer.analyze(
                url=url,
                host=host,
                dom=dom,
            )
            ssl_cert = rec.get("SSL_cert")
            tls = {
                "hostname_matches": bool(ssl_cert) and url.lower().startswith("https://"),
                "expired": False,
                "self_signed": False,
                "error": None if url.lower().startswith("https://") else "no_tls",
            }
            res = intention_analyzer.analyze(
                dom=dom,
                tls=tls,
                tier1=tier1,
                tier2={"score": 0, "brand_match": None},
                host=host,
                url=url,
            )
            feats = res["features"]
            X_real.append([float(feats.get(name, 0) or 0) for name in FEATURE_NAMES])
            y_real.append(label)
    return X_real, y_real


def _make_vn_sample(rng: random.Random, kind: str) -> tuple[list[float], int]:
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
    elif kind == "static_benign":
        f["forms"] = 0
        f["inputs"] = 0
        f["text_length"] = rng.randint(30, 600)
        f["tls_valid"] = rng.choice([0, 1])
        f["tier1_score"] = 0
        f["visual_score"] = 0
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
    X_real, y_real = _load_lnu_phish_samples()
    if X_real:
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        eval_model = LGBMClassifier(
            n_estimators=80,
            max_depth=4,
            learning_rate=0.08,
            num_leaves=15,
            random_state=42,
            verbose=-1,
        )
        probs = cross_val_predict(
            eval_model, np.array(X_real), np.array(y_real), cv=cv, method="predict_proba"
        )[:, 1]
        preds = (probs >= 0.5).astype(int)
        print(
            f"LNU-Phish 5-fold CV ({len(X_real)} real HTMLs: {sum(y_real)} mal / {len(y_real)-sum(y_real)} ben) -> "
            f"Acc={accuracy_score(y_real, preds):.3f}, "
            f"Prec={precision_score(y_real, preds):.3f}, "
            f"Rec={recall_score(y_real, preds):.3f}, "
            f"F1={f1_score(y_real, preds):.3f}, "
            f"AUC={roc_auc_score(y_real, probs):.3f}"
        )

    rng = random.Random(42)
    X_vn: list[list[float]] = []
    y_vn: list[int] = []
    kinds = [
        "phish_otp",
        "phish_pin_cccd",
        "news_hard_negative",
        "merchant_benign",
        "static_benign",
        "allowlisted_official",
    ]
    for _ in range(180):
        vec, label = _make_vn_sample(rng, rng.choice(kinds))
        X_vn.append(vec)
        y_vn.append(label)

    X_all = X_real + X_vn
    y_all = y_real + y_vn

    base = LGBMClassifier(
        n_estimators=80,
        max_depth=4,
        learning_rate=0.08,
        num_leaves=15,
        random_state=42,
        verbose=-1,
    )
    calibrated = CalibratedClassifierCV(base, cv=5, method="sigmoid")
    calibrated.fit(np.array(X_all), np.array(y_all))

    out_path = BACKEND_DIR / "app" / "data" / "tier3_lgbm.joblib"
    joblib.dump({"model": calibrated, "feature_names": FEATURE_NAMES}, out_path)
    print(f"Saved calibrated LightGBM model to {out_path} ({len(X_real)} real + {len(X_vn)} VN = {len(X_all)} samples)")


if __name__ == "__main__":
    main()
