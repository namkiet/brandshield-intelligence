from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

from ..config import Settings
from ..storage import CaseStore
from .baseline import Tier1Analyzer
from .decision import build_decision, map_verdict
from .sandbox import BrowserManager, SandboxError
from .url_guard import GuardError, UrlGuard, sanitize_url

VN_TZ = timezone(timedelta(hours=7))


class ScanRejectedError(Exception):
    """Raised when URL validation or SSRF guard rejects the input (HTTP 400)."""

    def __init__(self, code: str, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail


_PIN_RE = re.compile(r"(?<![a-z0-9])pin(?:code)?(?![a-z0-9])|mã\s*pin")


def _classify_inputs(inputs: list[dict]) -> list[str]:
    fields: list[str] = []
    for inp in inputs:
        itype = str(inp.get("type", "")).lower()
        name = str(inp.get("name", "")).lower()
        placeholder = str(inp.get("placeholder", "")).lower()
        combined = f"{itype} {name} {placeholder}"
        if "otp" in combined or "mã xác" in combined:
            if "otp_6_digits" not in fields:
                fields.append("otp_6_digits")
        elif _PIN_RE.search(combined):
            if "pin_6_digits" not in fields:
                fields.append("pin_6_digits")
        elif itype == "password" or "mật khẩu" in combined or "password" in combined:
            if "password" not in fields:
                fields.append("password")
        elif "cccd" in combined or "cmnd" in combined:
            if "cccd" not in fields:
                fields.append("cccd")
        elif itype == "tel" or "sđt" in combined or "phone" in combined or "điện thoại" in combined:
            if "phone" not in fields:
                fields.append("phone")
    return fields


def _normalize_bbox(raw_bbox: object, label: str, confidence: float) -> dict | None:
    if isinstance(raw_bbox, (list, tuple)) and len(raw_bbox) == 4:
        x, y, w, h = raw_bbox
    elif isinstance(raw_bbox, dict):
        x = raw_bbox.get("x", 0.0)
        y = raw_bbox.get("y", 0.0)
        w = raw_bbox.get("w", 0.0)
        h = raw_bbox.get("h", 0.0)
    else:
        return None
    x_f = max(0.0, min(1.0, float(x)))
    y_f = max(0.0, min(1.0, float(y)))
    w_f = max(0.0, min(1.0 - x_f, float(w)))
    h_f = max(0.0, min(1.0 - y_f, float(h)))
    return {
        "x": x_f,
        "y": y_f,
        "w": w_f,
        "h": h_f,
        "label": label,
        "confidence": confidence,
    }


def _extract_preliminary_layer3(
    dom: dict,
    *,
    host: str = "",
    tier1: dict | None = None,
) -> dict:
    """Extract per-form DOM credential signals until LightGBM (N2.2) is wired."""
    forms = dom.get("forms") or []
    flat_inputs = dom.get("inputs") or []
    sensitive_fields: list[str] = []
    form_bbox = None
    external_form_action = False

    best_form = None
    best_fields: list[str] = []
    best_rank = -1
    high_risk_set = {"otp_6_digits", "pin_6_digits", "cccd", "card"}

    for form in forms:
        f_inputs = form.get("inputs") or []
        f_fields = _classify_inputs(f_inputs)
        for f in f_fields:
            if f not in sensitive_fields:
                sensitive_fields.append(f)
        if not f_fields:
            continue
        rank = (
            10 * len(set(f_fields) & high_risk_set)
            + len(f_fields)
            + (1 if form.get("bbox") is not None else 0)
        )
        if rank > best_rank:
            best_rank = rank
            best_form = form
            best_fields = f_fields

    if not sensitive_fields and flat_inputs:
        sensitive_fields = _classify_inputs(flat_inputs)
        if sensitive_fields and forms:
            best_form = next((f for f in forms if f.get("bbox") is not None), forms[0])
            best_fields = sensitive_fields

    has_credential_form = bool(sensitive_fields)
    if best_form is not None and best_fields:
        form_bbox = _normalize_bbox(
            best_form.get("bbox"), label="CREDENTIAL FORM", confidence=0.75
        )
        action = str(best_form.get("action") or "").strip()
        if action.startswith(("http://", "https://")) and host:
            action_host = (urlsplit(action).hostname or "").lower().rstrip(".")
            page_host = host.lower().rstrip(".")
            if action_host and action_host != page_host and not action_host.endswith("." + page_host):
                external_form_action = True

    urgency_cues: list[str] = []
    if tier1:
        urgency_cues = list((tier1.get("keyword_hits") or {}).get("urgency") or [])

    score = min(1.0, 0.25 * len(sensitive_fields) + (0.25 if external_form_action else 0.0))

    return {
        "has_credential_form": has_credential_form,
        "sensitive_fields": sensitive_fields,
        "external_form_action": external_form_action,
        "urgency_cues": urgency_cues[:8],
        "intention_score": round(score, 3),
        "form_bbox": form_bbox,
    }


def _map_layer1(tier1: dict) -> dict:
    brand_match = tier1.get("brand_match") or {}
    kw_hits = tier1.get("keyword_hits") or {}
    all_keywords: list[str] = []
    for category, words in kw_hits.items():
        if category == "brand":
            continue
        for w in words:
            if w not in all_keywords:
                all_keywords.append(w)

    host_features = tier1.get("host_features") or {}
    similarity = brand_match.get("similarity")
    if similarity is None:
        similarity = 1.0 if brand_match.get("brand_id") else 0.0

    signal_codes = {sig.get("code") for sig in (tier1.get("signals") or [])}
    homograph_detected = bool(
        host_features.get("has_mixed_scripts")
        or "HOMOGRAPH_BRAND" in signal_codes
    )

    return {
        "registered_domain": tier1.get("registrable_domain"),
        "is_allowlisted": bool(tier1.get("allowlisted", False)),
        "matched_brand_lexical": brand_match.get("display_name"),
        "typosquat_similarity": round(float(similarity), 3),
        "homograph_detected": homograph_detected,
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
            f"Chưa phát hiện dấu hiệu giả mạo thương hiệu đối với {layer1['registered_domain'] or input_url}."
        )
        action = "Không cần gỡ trang; đánh dấu Không phải mạo danh (MARKED_BENIGN) nếu cần xác nhận."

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
        sanitized_input_url = sanitize_url(normalized_url)
        if not force_rescan:
            cached = self.store.get_cached_case(sanitized_input_url)
            if cached is not None:
                cached["source"] = source
                return cached

        now = datetime.now(VN_TZ)
        case_id = f"case_{now.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        scanned_at = now.isoformat()
        started = time.perf_counter()

        # Step 3: Safe Sandbox capture
        try:
            capture = await self.manager.capture(guard_result.target)
        except SandboxError as exc:
            err_code = exc.code.upper()
            if "BLOCKED" in err_code:
                capture_status = "BLOCKED_SSRF"
            elif "TIMEOUT" in err_code:
                capture_status = "TIMEOUT"
            else:
                capture_status = "UNREACHABLE"
            return self._failed_capture_result(
                case_id=case_id,
                scanned_at=scanned_at,
                input_url=sanitized_input_url,
                source=source,
                capture_status=capture_status,
                reason=f"{exc.code}: {exc.message}",
                capture_ms=int((time.perf_counter() - started) * 1000),
            )

        self.store.save_screenshot(case_id, capture.screenshot_png)
        self.store.save_html(case_id, capture.html)

        # Step 4: AI Core (Tier 1 + preliminary Tier 3 DOM extraction; Tier 2 stubbed for N2.1)
        raw_final_url = capture.final_url or normalized_url
        final_url = sanitize_url(raw_final_url)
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
        final_host = (urlsplit(final_url).hostname or guard_result.host or "").lower()
        layer3 = _extract_preliminary_layer3(
            capture.dom,
            host=final_host,
            tier1=tier1_raw,
        )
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
            input_url=sanitized_input_url,
            decision=decision,
            layer1=layer1,
            layer3=layer3,
            sha256_hash=sha256_hash,
        )

        raw_chain = capture.redirect_chain or []
        redirect_chain = [
            sanitize_url(item["url"] if isinstance(item, dict) else str(item))
            for item in raw_chain
            if (isinstance(item, dict) and item.get("url")) or isinstance(item, str)
        ] or [final_url]

        tls_info = capture.tls or {}
        tls_valid = bool(
            tls_info
            and tls_info.get("hostname_matches")
            and not tls_info.get("expired")
            and not tls_info.get("not_yet_valid")
            and not tls_info.get("self_signed")
            and not tls_info.get("error")
        )
        tls_issuer = tls_info.get("issuer_org") or tls_info.get("issuer_cn")
        result = {
            "case_id": case_id,
            "scanned_at": scanned_at,
            "input_url": sanitized_input_url,
            "source": source,
            "capture": {
                "status": "OK",
                "final_url": final_url,
                "redirect_chain": redirect_chain,
                "http_status": capture.status_code,
                "tls_valid": tls_valid,
                "tls_issuer": tls_issuer,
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
        self.store.save_case(result, ttl_minutes=15)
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
        self.store.save_case(result, ttl_minutes=0)
        return result
