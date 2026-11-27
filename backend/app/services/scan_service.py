from __future__ import annotations

import hashlib
import json
import time
import uuid
from datetime import datetime, timedelta, timezone

from ..config import Settings
from ..storage import CaseStore
from .baseline import Tier1Analyzer
from .decision import build_decision, map_verdict
from .sandbox import BrowserManager, SandboxError
from .url_guard import GuardError, UrlGuard

VN_TZ = timezone(timedelta(hours=7))


class ScanRejectedError(Exception):
    """Raised when URL validation or SSRF guard rejects the input (HTTP 400)."""

    def __init__(self, code: str, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail


def _extract_preliminary_layer3(dom: dict) -> dict:
    """Extract basic DOM credential-form signals until LightGBM (N2.2) is wired."""
    forms = dom.get("forms") or []
    inputs = dom.get("inputs") or []
    sensitive_fields: list[str] = []
    form_bbox = None

    for inp in inputs:
        itype = str(inp.get("type", "")).lower()
        name = str(inp.get("name", "")).lower()
        placeholder = str(inp.get("placeholder", "")).lower()
        combined = f"{itype} {name} {placeholder}"
        if "otp" in combined or "mã xác" in combined:
            if "otp_6_digits" not in sensitive_fields:
                sensitive_fields.append("otp_6_digits")
        elif "pin" in combined:
            if "pin_6_digits" not in sensitive_fields:
                sensitive_fields.append("pin_6_digits")
        elif itype == "password" or "mật khẩu" in combined or "password" in combined:
            if "password" not in sensitive_fields:
                sensitive_fields.append("password")
        elif "cccd" in combined or "cmnd" in combined:
            if "cccd" not in sensitive_fields:
                sensitive_fields.append("cccd")
        elif itype == "tel" or "sđt" in combined or "phone" in combined or "điện thoại" in combined:
            if "phone" not in sensitive_fields:
                sensitive_fields.append("phone")

    has_credential_form = bool(sensitive_fields)
    if has_credential_form and forms:
        raw_bbox = forms[0].get("bbox")
        if isinstance(raw_bbox, dict):
            form_bbox = {
                "x": max(0.0, min(1.0, float(raw_bbox.get("x", 0.0)))),
                "y": max(0.0, min(1.0, float(raw_bbox.get("y", 0.0)))),
                "w": max(0.0, min(1.0, float(raw_bbox.get("w", 0.0)))),
                "h": max(0.0, min(1.0, float(raw_bbox.get("h", 0.0)))),
                "label": "CREDENTIAL FORM",
                "confidence": 0.75,
            }

    return {
        "has_credential_form": has_credential_form,
        "sensitive_fields": sensitive_fields,
        "external_form_action": False,
        "urgency_cues": [],
        "intention_score": round(min(1.0, 0.25 * len(sensitive_fields)), 3),
        "form_bbox": form_bbox,
    }


def _map_layer1(tier1: dict) -> dict:
    brand_match = tier1.get("brand_match") or {}
    kw_hits = tier1.get("keyword_hits") or {}
    all_keywords: list[str] = []
    for words in kw_hits.values():
        for w in words:
            if w not in all_keywords:
                all_keywords.append(w)

    host_features = tier1.get("host_features") or {}
    similarity = brand_match.get("similarity")
    if similarity is None:
        similarity = 1.0 if brand_match.get("brand_id") else 0.0

    return {
        "registered_domain": tier1.get("registrable_domain"),
        "is_allowlisted": bool(tier1.get("allowlisted", False)),
        "matched_brand_lexical": brand_match.get("display_name"),
        "typosquat_similarity": round(float(similarity), 3),
        "homograph_detected": bool(host_features.get("has_punycode") or host_features.get("has_non_ascii")),
        "suspicious_keywords": all_keywords[:12],
        "suspicious_tld": bool(host_features.get("suspicious_tld", False)),
        "baseline_score": round(min(max(float(tier1.get("score", 0)) / 100.0, 0.0), 1.0), 3),
        "baseline_verdict": map_verdict(tier1.get("label", "BENIGN")),
    }


def _build_template_summary(
    *,
    input_url: str,
    decision: dict,
    layer1: dict,
    layer3: dict,
    sha256_hash: str,
) -> dict:
    verdict = decision["verdict"]
    bullets: list[str] = []
    if layer1["is_allowlisted"]:
        bullets.append(
            f"Tên miền {layer1['registered_domain']} nằm trong Allowlist thương hiệu chính chủ."
        )
    else:
        bullets.append(
            f"Tầng 1 (Lexical Baseline): điểm {layer1['baseline_score']}, "
            f"từ khóa nghi ngờ: {', '.join(layer1['suspicious_keywords']) or 'không có'}."
        )

    if layer3["has_credential_form"]:
        bullets.append(
            f"Phát hiện biểu mẫu có trường nhạy cảm: {', '.join(layer3['sensitive_fields'])}."
        )
    else:
        bullets.append("Chưa phát hiện biểu mẫu thu thập OTP/PIN/CCCD trên trang.")

    bullets.append("Lưu ý: Tầng 2 (Visual ONNX) và Tầng 3 (LightGBM) sẽ hoàn thiện ở N2.1/N2.2.")

    if verdict == "IMPOSTOR_SUSPECTED":
        summary_vi = (
            f"Tên miền {layer1['registered_domain'] or input_url} có dấu hiệu giả mạo "
            f"từ Tầng 1 (risk_score = {decision['risk_score']})."
        )
        action = "Chuyển chuyên viên SecOps xác nhận cảnh báo sớm và lập hồ sơ kiểm tra."
    elif verdict == "ABSTAIN_NEEDS_REVIEW":
        summary_vi = (
            f"Trang {layer1['registered_domain'] or input_url} có tín hiệu mập mờ ở Tầng 1 "
            f"(risk_score = {decision['risk_score']}), hệ thống từ chối kết luận tự động (Abstain)."
        )
        action = "Chuyển hàng đợi SecOps xác minh thủ công trước khi ra quyết định."
    else:
        summary_vi = (
            f"Chưa ghi nhận dấu hiệu giả mạo rõ rệt từ Tầng 1 đối với {layer1['registered_domain'] or input_url}."
        )
        action = "Không cần gỡ trang; đánh dấu An toàn."

    return {
        "summary_vi": summary_vi,
        "evidence_bullets": bullets,
        "recommended_action": action,
        "sha256_hash": sha256_hash,
        "prompt_injection_detected": False,
    }


def compute_canonical_sha256(
    *,
    final_url: str,
    scanned_at: str,
    screenshot_sha256: str,
    signals: dict,
) -> str:
    raw = (
        f"{final_url}|{scanned_at}|{screenshot_sha256}|"
        f"{json.dumps(signals, sort_keys=True, ensure_ascii=False)}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class ScanService:
    def __init__(
        self,
        settings: Settings,
        manager: BrowserManager,
        store: CaseStore,
        guard: UrlGuard,
    ) -> None:
        self.settings = settings
        self.manager = manager
        self.store = store
        self.guard = guard
        self.tier1 = Tier1Analyzer()

    async def scan(
        self,
        raw_url: str,
        *,
        source: str = "QUICK_CHECK",
        force_rescan: bool = False,
    ) -> dict:
        # Step 1 & 2: Pre-flight URL normalization & SSRF guard (HTTP 400 on failure)
        try:
            parsed = self.guard.inspect(raw_url)
            guard_result = self.guard.validate_target(parsed)
        except GuardError as exc:
            raise ScanRejectedError(exc.code, exc.message, exc.detail) from exc

        normalized_url = guard_result.normalized_url
        if not force_rescan:
            cached = self.store.get_cached_case(normalized_url)
            if cached is not None:
                return cached

        now = datetime.now(VN_TZ)
        case_id = f"case_{now.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        scanned_at = now.isoformat()
        started = time.perf_counter()

        # Step 3: Safe Sandbox capture
        try:
            capture = await self.manager.capture(guard_result.target)
        except SandboxError as exc:
            capture_status = "TIMEOUT" if "TIMEOUT" in exc.code.upper() else "UNREACHABLE"
            return self._failed_capture_result(
                case_id=case_id,
                scanned_at=scanned_at,
                input_url=normalized_url,
                source=source,
                capture_status=capture_status,
                reason=f"{exc.code}: {exc.message}",
                capture_ms=int((time.perf_counter() - started) * 1000),
            )

        self.store.save_screenshot(case_id, capture.screenshot_png)
        self.store.save_html(case_id, capture.html)

        # Step 4: AI Core (Tier 1 + preliminary Tier 3 DOM extraction; Tier 2 stubbed for N2.1)
        final_url = capture.final_url or normalized_url
        tier1_raw = self.tier1.analyze(
            host=guard_result.host,
            url=final_url,
            dom=capture.dom,
            tls=capture.tls,
        )
        layer1 = _map_layer1(tier1_raw)
        layer2 = {
            "detected_brand": None,
            "visual_similarity": 0.0,
            "brand_domain_mismatch": False,
            "matched_reference": None,
            "logo_bbox": None,
            "visual_latency_ms": 0,
        }
        layer3 = _extract_preliminary_layer3(capture.dom)
        signals = {
            "layer1_lexical": layer1,
            "layer2_visual": layer2,
            "layer3_intention": layer3,
        }

        # Step 5: Decision Layer
        decision = build_decision(tier1_raw, layer3)

        # Step 6: Canonical SHA-256 & Grounded Summary
        sha256_hash = compute_canonical_sha256(
            final_url=final_url,
            scanned_at=scanned_at,
            screenshot_sha256=capture.screenshot_sha256,
            signals=signals,
        )
        evidence_summary = _build_template_summary(
            input_url=normalized_url,
            decision=decision,
            layer1=layer1,
            layer3=layer3,
            sha256_hash=sha256_hash,
        )

        tls_info = capture.tls or {}
        result = {
            "case_id": case_id,
            "scanned_at": scanned_at,
            "input_url": normalized_url,
            "source": source,
            "capture": {
                "status": "OK",
                "final_url": final_url,
                "redirect_chain": capture.redirect_chain or [final_url],
                "http_status": capture.status_code,
                "tls_valid": bool(tls_info.get("valid", False)),
                "tls_issuer": tls_info.get("issuer"),
                "screenshot_url": f"/api/v1/artifacts/{case_id}/screenshot",
                "official_reference_url": None,
                "capture_ms": int(capture.timings.get("sandbox_ms", 0)),
            },
            "signals": signals,
            "decision": decision,
            "evidence_summary": evidence_summary,
            "review": {
                "status": "PENDING",
                "analyst_note": "",
                "reviewed_by": None,
                "reviewed_at": None,
            },
        }
        self.store.save_case(result)
        return result

    def _failed_capture_result(
        self,
        *,
        case_id: str,
        scanned_at: str,
        input_url: str,
        source: str,
        capture_status: str,
        reason: str,
        capture_ms: int,
    ) -> dict:
        signals = {
            "layer1_lexical": {
                "registered_domain": None,
                "is_allowlisted": False,
                "matched_brand_lexical": None,
                "typosquat_similarity": 0.0,
                "homograph_detected": False,
                "suspicious_keywords": [],
                "suspicious_tld": False,
                "baseline_score": 0.0,
                "baseline_verdict": "ABSTAIN_NEEDS_REVIEW",
            },
            "layer2_visual": {
                "detected_brand": None,
                "visual_similarity": 0.0,
                "brand_domain_mismatch": False,
                "matched_reference": None,
                "logo_bbox": None,
                "visual_latency_ms": 0,
            },
            "layer3_intention": {
                "has_credential_form": False,
                "sensitive_fields": [],
                "external_form_action": False,
                "urgency_cues": [],
                "intention_score": 0.0,
                "form_bbox": None,
            },
        }
        sha256_hash = compute_canonical_sha256(
            final_url=input_url,
            scanned_at=scanned_at,
            screenshot_sha256="capture_failed",
            signals=signals,
        )
        result = {
            "case_id": case_id,
            "scanned_at": scanned_at,
            "input_url": input_url,
            "source": source,
            "capture": {
                "status": capture_status,
                "final_url": None,
                "redirect_chain": [],
                "http_status": None,
                "tls_valid": False,
                "tls_issuer": None,
                "screenshot_url": None,
                "official_reference_url": None,
                "capture_ms": capture_ms,
            },
            "signals": signals,
            "decision": {
                "verdict": "ABSTAIN_NEEDS_REVIEW",
                "risk_score": 50.0,
                "calibrated_prob": 0.5,
                "confidence": 0.5,
                "abstain_reason": f"Không thể thu thập trang trong Sandbox ({reason}).",
                "triggered_rules": ["CAPTURE_FAILED_ABSTAIN"],
            },
            "evidence_summary": {
                "summary_vi": f"Sandbox không thể truy cập trang ({reason}). Hệ thống chuyển trạng thái ABSTAIN để chuyên viên kiểm tra.",
                "evidence_bullets": [reason],
                "recommended_action": "Kiểm tra lại URL hoặc xác minh thủ công.",
                "sha256_hash": sha256_hash,
                "prompt_injection_detected": False,
            },
            "review": {
                "status": "PENDING",
                "analyst_note": "",
                "reviewed_by": None,
                "reviewed_at": None,
            },
        }
        self.store.save_case(result)
        return result
