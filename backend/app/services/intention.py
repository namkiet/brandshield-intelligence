from __future__ import annotations

import json
import logging
import math
import re
import time
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit

from ..config import Settings

logger = logging.getLogger(__name__)

APP_DIR = Path(__file__).resolve().parent.parent
BRANDS_PATH = APP_DIR / "data" / "brands.json"

_OTP_RE = re.compile(r"(?<![a-z0-9])otp(?![a-z0-9])|one.?time|ma.?xac.?thuc|smart.?otp")
_PIN_RE = re.compile(r"(?<![a-z0-9])pin(?:code|input|num(?:ber)?)?(?![a-z0-9])|ma.?pin")
_CCCD_RE = re.compile(r"cccd|cmnd|can.?cuoc|sinh.?trac")
_CARD_RE = re.compile(
    r"(?<![a-z0-9])(?:card(?:_?number)?|credit|debit|cvv|cvc|expiry|the.?tin.?dung)(?![a-z0-9])"
)
_PHONE_RE = re.compile(
    r"(?<![a-z0-9])(?:phone|tel|telephone|dien.?thoai|so.?dien.?thoai|sdt)(?![a-z0-9])"
)
_EMAIL_RE = re.compile(r"email|e-mail")
_LOGIN_WORDS = (
    "dang nhap",
    "dang ky",
    "xac minh",
    "xac thuc",
    "tai khoan",
    "login",
    "sign in",
    "verify",
)
_URGENCY_WORDS = (
    "khan cap",
    "het han",
    "nhanh tay",
    "duy nhat",
    "trong 24 gio",
    "trong 24h",
    "ngay hom nay",
    "cuoi cung",
    "dung bo lo",
    "khoa tai khoan",
)
_CTA_WORDS = (
    "nhan ngay",
    "xac nhan ngay",
    "tiep tuc",
    "hoan tat",
    "nhan thuong",
    "dang ky ngay",
    "xac minh ngay",
)

_BIOMETRIC_WORDS = (
    "sinh trac hoc",
    "quet khuon mat",
    "mo camera",
    "khuon mat",
    "face id",
    "ekyc",
    "biometric",
    "camera xac thuc",
    "2345",
)


def _norm(value: object) -> str:
    text = str(value or "").replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower().strip()


def _host(value: str) -> str:
    try:
        host = (urlsplit(value).hostname or "").lower().rstrip(".")
    except ValueError:
        return ""
    return host[4:] if host.startswith("www.") else host


def _field_blob(item: dict) -> str:
    return _norm(
        " ".join(
            str(item.get(key, ""))
            for key in ("type", "id", "name", "placeholder", "autocomplete", "aria_label")
        )
    )


def _count_words(text: str, words: tuple[str, ...]) -> int:
    return sum(1 for word in words if word in text)


class IntentionAnalyzer:
    """Tier 3: credential-intention score from DOM/TLS/brand features.

    The feature vector is stable so a calibrated LightGBM model can replace the
    transparent starter weights once Q2 provides labeled data.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        payload = json.loads(BRANDS_PATH.read_text(encoding="utf-8"))
        self._suspicious_tlds = set(payload.get("suspicious_tlds", []))
        self._model = None
        self._model_name = "calibrated-rules-v1"
        self._load_optional_model()

    @property
    def model_name(self) -> str:
        return self._model_name

    def _load_optional_model(self) -> None:
        path = self.settings.tier3_model_path
        if not path:
            default_path = APP_DIR / "data" / "tier3_lgbm.joblib"
            if default_path.is_file():
                path = str(default_path)
        if not path or not Path(path).is_file():
            return
        try:
            import joblib

            loaded = joblib.load(path)
            if isinstance(loaded, dict) and "model" in loaded:
                self._model = loaded["model"]
                self._feature_names = list(loaded.get("feature_names") or [])
            else:
                self._model = loaded
                self._feature_names = []
            self._model_name = "lightgbm-calibrated-v1"
        except Exception as exc:  # noqa: BLE001 - optional model must not break scans
            logger.warning("Failed to load Tier 3 LightGBM model (%s): %s", path, exc)
            self._model = None
            self._feature_names = []
            self._model_name = "calibrated-rules-v1"

    def analyze(
        self,
        *,
        dom: dict,
        tls: dict | None,
        tier1: dict,
        tier2: dict,
        host: str,
        url: str,
    ) -> dict:
        started = time.perf_counter()
        dom = dom or {}
        tier1 = tier1 or {}
        tier2 = tier2 or {}
        inputs = dom.get("inputs") or []
        forms = dom.get("forms") or []
        buttons = dom.get("buttons") or []
        counts = dom.get("counts") or {}
        text = _norm(dom.get("text_excerpt") or "")
        title = _norm(dom.get("title") or "")
        page_host = _host(url) or _norm(host)

        password_fields = 0
        otp_fields = 0
        pin_fields = 0
        cccd_fields = 0
        card_fields = 0
        phone_fields = 0
        email_fields = 0
        credential_fields = 0
        password_autocomplete_off = False
        password_with_autocomplete = 0

        for item in inputs:
            blob = _field_blob(item)
            field_type = _norm(item.get("type"))
            is_password = field_type == "password"
            is_otp = bool(_OTP_RE.search(blob))
            is_pin = bool(_PIN_RE.search(blob))
            is_cccd = bool(_CCCD_RE.search(blob))
            is_card = bool(_CARD_RE.search(blob))
            is_phone = field_type == "tel" or bool(_PHONE_RE.search(blob))
            is_email = field_type == "email" or bool(_EMAIL_RE.search(blob))
            password_fields += int(is_password)
            otp_fields += int(is_otp)
            pin_fields += int(is_pin)
            cccd_fields += int(is_cccd)
            card_fields += int(is_card)
            phone_fields += int(is_phone)
            email_fields += int(is_email)
            credential_fields += int(
                is_password or is_otp or is_card or is_cccd or is_pin
            )
            if is_password:
                autocomplete = _norm(item.get("autocomplete"))
                if autocomplete in {"", "off", "none"}:
                    password_autocomplete_off = True
                else:
                    password_with_autocomplete += 1

        credential_form = False
        external_form_actions = 0
        http_form_actions = 0
        missing_form_actions = 0
        for form in forms:
            action = str(form.get("action") or "")
            action_host = _host(action)
            if not action_host:
                missing_form_actions += 1
            elif not (
                action_host == page_host
                or action_host.endswith("." + page_host)
                or page_host.endswith("." + action_host)
            ):
                external_form_actions += 1
            if action.lower().startswith("http://"):
                http_form_actions += 1
            for item in form.get("inputs") or []:
                blob = _field_blob(item)
                if (
                    _norm(item.get("type")) == "password"
                    or _OTP_RE.search(blob)
                    or _PIN_RE.search(blob)
                    or _CCCD_RE.search(blob)
                    or _CARD_RE.search(blob)
                ):
                    credential_form = True
                    break

        # A form that pairs a phone number with OTP/password/CCCD/PIN is a much
        # stronger credential-harvesting pattern than any single field alone.
        # This is a rule feature, so it stays auditable and can be replaced by
        # the calibrated model later.
        credential_combo = bool(
            credential_form
            and phone_fields > 0
            and (password_fields or otp_fields or cccd_fields or pin_fields or card_fields)
        )

        keyword_hits = tier1.get("keyword_hits") or {}
        credential_keywords = len(keyword_hits.get("credential") or [])
        urgency_keywords = len(keyword_hits.get("urgency") or [])
        reward_keywords = len(keyword_hits.get("reward") or [])
        banking_keywords = len(keyword_hits.get("banking") or [])

        brand_match = tier1.get("brand_match") or {}
        brand_name = _norm(brand_match.get("display_name") or "")
        brand_in_title = bool(brand_name and brand_name in title)
        brand_in_text = bool(brand_name and brand_name in text)
        is_domain_brand = brand_match.get("match_type") in {
            "homograph",
            "exact_brand_other_tld",
            "typosquat",
            "brand_in_domain",
            "brand_in_subdomain",
        }
        brand_domain_mismatch = is_domain_brand and not bool(tier1.get("allowlisted"))
        allowlisted = bool(tier1.get("allowlisted"))
        https = str(url).lower().startswith("https://")
        tls_valid = bool(
            tls
            and not tls.get("error")
            and tls.get("hostname_matches")
            and not tls.get("expired")
            and not tls.get("self_signed")
        )
        tls_error = bool(tls and tls.get("error"))
        host_features = tier1.get("host_features") or {}
        tld = _norm(host_features.get("tld") or "")
        suspicious_tld = tld in self._suspicious_tlds or any(
            signal.get("code") == "SUSPICIOUS_TLD"
            for signal in (tier1.get("signals") or [])
        )
        visual_brand_match = bool((tier2.get("brand_match") or {}).get("brand_id"))
        visual_score = int(tier2.get("score") or 0)
        tier1_score = int(tier1.get("score") or 0)
        login_keywords = _count_words(text + " " + title, _LOGIN_WORDS)
        cta_urgency = any(
            any(word in _norm(button.get("text")) for word in _CTA_WORDS)
            for button in buttons
        )
        biometric_btn = next(
            (
                button
                for button in buttons
                if any(word in _norm(button.get("text")) for word in ("camera", "khuon mat", "sinh trac"))
                and isinstance(button.get("bbox"), list)
                and len(button.get("bbox")) == 4
                and float(button["bbox"][2]) > 0
                and float(button["bbox"][3]) > 0
            ),
            None,
        )
        biometric_bbox = None
        if biometric_btn is not None:
            bx = float(biometric_btn["bbox"][0])
            by = float(biometric_btn["bbox"][1])
            bw = float(biometric_btn["bbox"][2])
            bh = float(biometric_btn["bbox"][3])
            if 0.0 <= bx < 1.0 and 0.0 <= by < 1.0:
                biometric_bbox = {
                    "x": round(bx, 4),
                    "y": round(by, 4),
                    "w": round(min(bw, 1.0 - bx), 4),
                    "h": round(min(bh, 1.0 - by), 4),
                    "label": "BIOMETRIC CAMERA",
                    "confidence": 0.9,
                }
        biometric_camera_request = (
            _count_words(text + " " + title, _BIOMETRIC_WORDS) >= 2
            or biometric_btn is not None
        )
        iframe_count = int(counts.get("iframes") or 0)
        text_length = int(dom.get("text_length") or len(text))
        form_count = len(forms)
        input_count = len(inputs)

        features = {
            "password_fields": password_fields,
            "otp_fields": otp_fields,
            "pin_fields": pin_fields,
            "cccd_fields": cccd_fields,
            "card_fields": card_fields,
            "phone_fields": phone_fields,
            "email_fields": email_fields,
            "credential_fields": credential_fields,
            "credential_form": credential_form,
            "credential_combo": credential_combo,
            "forms": form_count,
            "inputs": input_count,
            "external_form_actions": external_form_actions,
            "http_form_actions": http_form_actions,
            "missing_form_actions": missing_form_actions,
            "login_keywords": login_keywords,
            "urgency_keywords": urgency_keywords,
            "reward_keywords": reward_keywords,
            "banking_keywords": banking_keywords,
            "credential_keywords": credential_keywords,
            "brand_in_title": brand_in_title,
            "brand_in_text": brand_in_text,
            "brand_domain_mismatch": brand_domain_mismatch,
            "allowlisted": allowlisted,
            "https": https,
            "tls_valid": tls_valid,
            "tls_error": tls_error,
            "suspicious_tld": suspicious_tld,
            "visual_brand_match": visual_brand_match,
            "visual_score": visual_score,
            "tier1_score": tier1_score,
            "text_length": text_length,
            "iframe_count": iframe_count,
            "password_autocomplete_off": password_autocomplete_off,
            "cta_urgency": cta_urgency,
            "biometric_camera_request": biometric_camera_request,
            "high_risk_financial_form": bool(
                otp_fields > 0 or pin_fields > 0 or cccd_fields > 0 or card_fields > 0
            ),
            "generic_login_form": bool(
                password_fields > 0
                and otp_fields == 0
                and pin_fields == 0
                and cccd_fields == 0
                and card_fields == 0
            ),
        }

        contributions = self._contributions(features)
        rule_points = max(0, min(100, round(sum(item["points"] for item in contributions))))
        if self._model is not None and getattr(self, "_feature_names", None):
            try:
                vec = [[float(features.get(name, 0) or 0) for name in self._feature_names]]
                lgb_prob = float(self._model.predict_proba(vec)[0][1])
                if features.get("allowlisted"):
                    lgb_prob = min(lgb_prob, 0.15) if rule_points > 0 else 0.0
                probability = round(max(0.0, min(1.0, lgb_prob)), 4)
                points = max(0, min(100, round(probability * 100)))
                if features.get("allowlisted"):
                    points = min(points, rule_points)
            except Exception:  # noqa: BLE001
                points = rule_points
                probability = round(1 / (1 + math.exp(-(points - 50) / 12)), 4)
        else:
            points = rule_points
            probability = round(1 / (1 + math.exp(-(points - 50) / 12)), 4)
        # Safety floor: a calibrated model must never downgrade a page that
        # visibly collects OTP/PIN/CCCD/card below the transparent rule score.
        # This matters most when Tier 2 is unavailable and the weighted blend
        # has less evidence, which previously let such pages fall to BENIGN.
        if features.get("high_risk_financial_form") and points < rule_points:
            points = rule_points
            probability = round(
                max(probability, 1 / (1 + math.exp(-(points - 50) / 12))), 4
            )
        if (
            features.get("generic_login_form")
            and not features.get("high_risk_financial_form")
            and not features.get("brand_domain_mismatch")
            and not features.get("http_form_actions")
            and not features.get("tls_error")
        ):
            points = min(points, 64)
            probability = min(probability, 0.64)
        label = "IMPOSTOR" if points >= 65 else "ABSTAIN" if points >= 35 else "BENIGN"
        if label == "IMPOSTOR":
            confidence = min(0.97, 0.6 + (points - 65) / 90)
        elif label == "BENIGN":
            confidence = min(0.95, 0.6 + (35 - points) / 90)
        else:
            confidence = 0.5

        contributions.sort(key=lambda item: item["points"], reverse=True)
        return {
            "available": True,
            "score": points,
            "probability": probability,
            "label": label,
            "confidence": round(confidence, 3),
            "model": self._model_name,
            "features": features,
            "top_features": contributions[:8],
            "biometric_bbox": biometric_bbox,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        }

    def _contributions(self, features: dict) -> list[dict]:
        weights = [
            ("credential_form", 12, "Form có ô mật khẩu/OTP/thẻ"),
            ("credential_combo", 10, "Form thu thập SĐT + OTP/mật khẩu/CCCD"),
            ("password_fields", 10, "Có ô mật khẩu"),
            ("otp_fields", 10, "Có ô OTP/PIN/CCCD"),
            ("pin_fields", 4, "Có ô PIN"),
            ("cccd_fields", 6, "Yêu cầu CCCD/CMND"),
            ("card_fields", 8, "Yêu cầu thông tin thẻ"),
            ("phone_fields", 2, "Có ô số điện thoại"),
            ("email_fields", 1, "Có ô email"),
            ("external_form_actions", 16, "Form gửi dữ liệu sang domain khác"),
            ("http_form_actions", 8, "Form gửi qua HTTP không mã hoá"),
            ("missing_form_actions", 2, "Form thiếu action rõ ràng"),
            ("login_keywords", 5, "Nội dung đăng nhập/xác minh"),
            ("urgency_keywords", 5, "Từ khoá hối thúc"),
            ("reward_keywords", 5, "Từ khoá nhận thưởng/quà"),
            ("banking_keywords", 3, "Từ khoá ngân hàng/tài khoản"),
            ("credential_keywords", 6, "Từ khoá thu thập thông tin đăng nhập"),
            ("brand_in_title", 6, "Tên thương hiệu trong tiêu đề"),
            ("brand_in_text", 4, "Tên thương hiệu trong nội dung"),
            ("brand_domain_mismatch", 10, "Thương hiệu không khớp domain chính chủ"),
            ("suspicious_tld", 6, "Tên miền đuôi rủi ro cao"),
            ("iframe_count", 3, "Có iframe nhúng"),
            ("password_autocomplete_off", 4, "Ô mật khẩu tắt autocomplete"),
            ("cta_urgency", 4, "Nút CTA hối thúc"),
            ("biometric_camera_request", 8, "Yêu cầu mở Camera / Sinh trắc học (eKYC)"),
        ]
        contributions: list[dict] = []
        for code, points, label in weights:
            value = features.get(code)
            if isinstance(value, bool):
                applied = value
                amount = points
            elif isinstance(value, (int, float)):
                applied = value > 0
                amount = points if code in {"password_fields", "otp_fields"} else points
            else:
                applied = False
                amount = 0
            if applied:
                contributions.append(
                    {
                        "code": code,
                        "label": label,
                        "points": amount,
                        "value": value,
                    }
                )

        if not features.get("https"):
            contributions.append(
                {"code": "no_https", "label": "Không dùng HTTPS", "points": 6, "value": True}
            )
        if features.get("tls_error"):
            contributions.append(
                {"code": "tls_error", "label": "Lỗi chứng chỉ TLS", "points": 4, "value": True}
            )
        if features.get("text_length", 0) < 200:
            contributions.append(
                {"code": "thin_page", "label": "Trang có rất ít nội dung", "points": 3, "value": features.get("text_length")}
            )
        if features.get("inputs", 0) > 10:
            contributions.append(
                {"code": "many_inputs", "label": "Form có nhiều ô nhập", "points": 3, "value": features.get("inputs")}
            )
        if features.get("tier1_score"):
            contributions.append(
                {
                    "code": "tier1_score",
                    "label": "Điểm lexical Tier 1",
                    "points": round(features["tier1_score"] * 0.20, 1),
                    "value": features["tier1_score"],
                }
            )
        if features.get("visual_score"):
            contributions.append(
                {
                    "code": "visual_score",
                    "label": "Điểm logo Tier 2",
                    "points": round(features["visual_score"] * 0.15, 1),
                    "value": features["visual_score"],
                }
            )
        if features.get("allowlisted"):
            contributions.append(
                {"code": "allowlisted", "label": "Domain chính chủ (allowlist)", "points": -60, "value": True}
            )
        return contributions
