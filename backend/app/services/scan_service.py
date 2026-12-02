from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from ..config import Settings
from ..storage import CaseStore
from .baseline import Tier1Analyzer
from .decision import build_contract_decision, map_verdict
from .intention import (
    _CARD_RE,
    _CCCD_RE,
    _OTP_RE,
    _PHONE_RE,
    _PIN_RE,
    IntentionAnalyzer,
    _field_blob,
)
from .qr_decoder import decode_qr_codes
from .sandbox import BrowserManager, SandboxError
from .summary import SummaryGenerator
from .url_guard import GuardError, ScanRedactionContext, UrlGuard, sanitize_url
from .visual_matcher import VisualMatcher

VN_TZ = timezone(timedelta(hours=7))

_CREDENTIAL_TYPES = {"otp_6_digits", "pin_6_digits", "password", "cccd", "card"}
_INJECTION_RE = re.compile(
    r"(ignore\s+(all\s+)?((previous|prior)\s+)?instructions|"
    r"system\s+prompt|"
    r"bỏ\s+qua\s+(mọi|tất\s+cả)\s+(chỉ\s+dẫn|hướng\s+dẫn)|"
    r"mark\s+as\s+benign)",
    re.IGNORECASE,
)


class ScanRejectedError(Exception):
    """Raised when URL validation or SSRF guard rejects the input (HTTP 400)."""

    def __init__(self, code: str, message: str, detail: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.detail = detail


def _classify_inputs(inputs: list[dict]) -> list[str]:
    """Classify inputs using the exact same normalized regexes as IntentionAnalyzer."""
    fields: list[str] = []
    for inp in inputs:
        itype = str(inp.get("type", "")).lower()
        blob = _field_blob(inp)
        if _OTP_RE.search(blob) and "otp_6_digits" not in fields:
            fields.append("otp_6_digits")
        if _PIN_RE.search(blob) and "pin_6_digits" not in fields:
            fields.append("pin_6_digits")
        if (itype == "password" or "mat khau" in blob or "password" in blob) and "password" not in fields:
            fields.append("password")
        if _CCCD_RE.search(blob) and "cccd" not in fields:
            fields.append("cccd")
        if _CARD_RE.search(blob) and "card" not in fields:
            fields.append("card")
        if (itype == "tel" or _PHONE_RE.search(blob)) and "phone" not in fields:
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
        "confidence": max(0.0, min(1.0, float(confidence))),
    }


def _extract_preliminary_layer3(
    dom: dict,
    *,
    host: str = "",
    tier1: dict | None = None,
    tier3_raw: dict | None = None,
    qr_codes: list[dict] | None = None,
) -> dict:
    """Build contract Layer3Intention from DOM, modals, QR codes & IntentionAnalyzer."""
    forms = dom.get("forms") or []
    modals = dom.get("modals") or []
    flat_inputs = dom.get("inputs") or []
    sensitive_fields: list[str] = []
    form_bbox = None
    external_form_action = False
    modal_credential_form = False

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

    for modal in modals:
        m_inputs = modal.get("inputs") or []
        m_fields = _classify_inputs(m_inputs)
        for f in m_fields:
            if f not in sensitive_fields:
                sensitive_fields.append(f)
        if set(m_fields) & _CREDENTIAL_TYPES:
            modal_credential_form = True
            if modal.get("bbox") is not None:
                m_box = modal["bbox"]
                m_area = float(m_box[2]) * float(m_box[3]) if isinstance(m_box, (list, tuple)) and len(m_box) == 4 else 0.0
                b_box = best_form.get("bbox") if best_form else None
                b_area = float(b_box[2]) * float(b_box[3]) if isinstance(b_box, (list, tuple)) and len(b_box) == 4 else 0.0
                if best_form is None or m_area > b_area:
                    best_form = modal
                    best_fields = m_fields

    if not sensitive_fields and flat_inputs:
        sensitive_fields = _classify_inputs(flat_inputs)
        if sensitive_fields:
            for inp in flat_inputs:
                if set(_classify_inputs([inp])) & _CREDENTIAL_TYPES:
                    if inp.get("bbox") is not None:
                        best_form = {"bbox": inp.get("bbox"), "action": ""}
                        best_fields = sensitive_fields
                        break

    t3 = tier3_raw or {}
    t3_features = t3.get("features") or {}
    intention_prob = t3.get("probability")
    if intention_prob is None:
        intention_prob = min(1.0, float(t3.get("score", 0)) / 100.0)
    confidence = float(t3.get("confidence", 0.75))

    has_credential_form = bool(set(sensitive_fields) & _CREDENTIAL_TYPES) or bool(
        t3_features.get("credential_form")
    )
    if best_form is not None and (set(best_fields) & _CREDENTIAL_TYPES):
        form_bbox = _normalize_bbox(
            best_form.get("bbox"), label="CREDENTIAL FORM", confidence=confidence
        )
    for form in forms:
        action = str(form.get("action") or "").strip()
        if action.startswith(("http://", "https://")) and host:
            action_host = (urlsplit(action).hostname or "").lower().rstrip(".")
            page_host = host.lower().rstrip(".")
            same_site = (
                action_host == page_host
                or action_host.endswith("." + page_host)
                or page_host.endswith("." + action_host)
            )
            if action_host and not same_site:
                external_form_action = True
                break
    if t3_features.get("external_form_actions"):
        external_form_action = True

    urgency_cues: list[str] = []
    if tier1:
        urgency_cues = list((tier1.get("keyword_hits") or {}).get("urgency") or [])

    qrs = qr_codes or []
    qr_urls = [sanitize_url(q["text"]) for q in qrs if q.get("type") == "url" and q.get("text")]

    return {
        "has_credential_form": has_credential_form,
        "sensitive_fields": sensitive_fields,
        "external_form_action": external_form_action,
        "urgency_cues": urgency_cues[:8],
        "intention_score": round(float(intention_prob), 3),
        "form_bbox": form_bbox,
        "biometric_bbox": None,
        "has_modal": bool(modals),
        "modal_credential_form": modal_credential_form,
        "qr_present": bool(qrs),
        "qr_urls": qr_urls[:5],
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


def _map_layer2(tier2: dict | None, *, allowlisted: bool) -> dict:
    t2 = tier2 or {}
    brand_match = t2.get("brand_match") or {}
    detected_brand = brand_match.get("display_name")
    sim = float(brand_match.get("similarity") or t2.get("best_similarity") or 0.0)
    mismatch = bool(detected_brand and not allowlisted)
    logo_bbox = None
    if t2.get("logo_bbox") is not None:
        label = "BRAND MISMATCH" if mismatch else "BRAND REFERENCE"
        logo_bbox = _normalize_bbox(t2["logo_bbox"], label=label, confidence=sim)

    return {
        "detected_brand": detected_brand,
        "visual_similarity": round(sim, 3),
        "brand_domain_mismatch": mismatch,
        "matched_reference": f"reference_brands/{brand_match['brand_id']}.png" if brand_match.get("brand_id") else None,
        "logo_bbox": logo_bbox,
        "visual_latency_ms": int(round(float(t2.get("duration_ms", 0)))),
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
        self.visual_matcher = VisualMatcher(settings)
        self.intention = IntentionAnalyzer(settings)
        self.summary_gen = SummaryGenerator(settings)
        self._bg_tasks: set[asyncio.Task] = set()

    def _spawn_bg(self, coro) -> None:  # noqa: ANN001
        task = asyncio.create_task(coro)
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)

    async def drain_background_tasks(self, timeout: float = 10.0) -> None:
        if not self._bg_tasks:
            return
        pending = list(self._bg_tasks)
        try:
            await asyncio.wait_for(
                asyncio.gather(*pending, return_exceptions=True),
                timeout=timeout,
            )
        except TimeoutError:
            for t in pending:
                if not t.done():
                    t.cancel()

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
            guard_result = await asyncio.wait_for(
                asyncio.to_thread(self.guard.validate_target, parsed),
                timeout=5,
            )
        except TimeoutError as exc:
            raise ScanRejectedError(
                "DNS_TIMEOUT",
                f"Tra cứu DNS quá thời gian cho '{parsed.host_ascii}'.",
                "DNS resolution timed out after 5s.",
            ) from exc
        except GuardError as exc:
            raise ScanRejectedError(exc.code, exc.message, exc.detail) from exc

        normalized_url = guard_result.normalized_url
        sanitized_input_url = sanitize_url(normalized_url)
        try:
            has_fragment = bool(urlsplit(raw_url.strip()).fragment)
        except ValueError:
            has_fragment = False
        if not force_rescan and not has_fragment:
            cached = await asyncio.to_thread(self.store.get_cached_case, sanitized_input_url)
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
            neg_ttl = (
                0.0
                if (
                    has_fragment
                    or capture_status in {"BLOCKED_SSRF", "TIMEOUT"}
                    or err_code == "SANDBOX_BUSY"
                )
                else 0.5
            )
            return await self._failed_capture_result(
                case_id=case_id,
                scanned_at=scanned_at,
                input_url=sanitized_input_url,
                source=source,
                capture_status=capture_status,
                reason=f"{exc.code}: {exc.message}",
                capture_ms=int((time.perf_counter() - started) * 1000),
                ttl_minutes=neg_ttl,
            )

        warnings = list(capture.warnings or [])
        degraded_dom = not (capture.dom or {}) or any(
            "DOM EXTRACTION FAILED" in str(w).upper()
            or "HTML CAPTURE FAILED" in str(w).upper()
            for w in warnings
        )
        if degraded_dom:
            cap_status = "TIMEOUT" if any("TIMEOUT" in str(w).upper() for w in warnings) else "UNREACHABLE"
            neg_ttl = 0.0 if (has_fragment or cap_status == "TIMEOUT") else 0.5
            return await self._failed_capture_result(
                case_id=case_id,
                scanned_at=scanned_at,
                input_url=sanitized_input_url,
                source=source,
                capture_status=cap_status,
                reason="; ".join(warnings) or "Degraded capture with empty DOM",
                capture_ms=int((time.perf_counter() - started) * 1000),
                ttl_minutes=neg_ttl,
            )

        # Step 4: AI Core (Tier 1 + Tier 2 SigLIP 2 + Tier 3 Intention)
        raw_final_url = capture.final_url or normalized_url
        final_url = sanitize_url(raw_final_url)
        final_host = (urlsplit(final_url).hostname or guard_result.host or "").lower()

        tier1_raw = self.tier1.analyze(
            host=final_host or guard_result.host,
            url=final_url,
            dom=capture.dom,
            tls=capture.tls,
        )

        if self.settings.visual_enabled and (self.visual_matcher.ready or self.visual_matcher.can_retry()):
            try:
                tier2_raw = await asyncio.wait_for(
                    asyncio.to_thread(
                        self.visual_matcher.match,
                        capture.screenshot_png,
                        capture.dom,
                        final_host or guard_result.host,
                    ),
                    timeout=5.0,
                )
            except Exception:  # noqa: BLE001 - vision failure/timeout must never fail a scan
                tier2_raw = {"available": False, "score": 0, "brand_match": None, "duration_ms": 0}
        else:
            tier2_raw = {"available": False, "score": 0, "brand_match": None, "duration_ms": 0}

        tier3_raw = self.intention.analyze(
            host=final_host or guard_result.host,
            dom=capture.dom,
            url=final_url,
            tls=capture.tls,
            tier1=tier1_raw,
            tier2=tier2_raw,
        )

        raw_qr_codes = await asyncio.to_thread(decode_qr_codes, capture.screenshot_png)
        raw_qr_urls = [str(q.get("text") or "") for q in raw_qr_codes if q.get("type") == "url" and q.get("text")]
        raw_dialogs = list(getattr(capture, "dialogs", None) or [])
        raw_opened_pages = list(getattr(capture, "opened_pages", None) or [])
        raw_chain = capture.redirect_chain or []
        chain_urls = [
            item["url"] if isinstance(item, dict) else str(item)
            for item in raw_chain
            if (isinstance(item, dict) and item.get("url")) or isinstance(item, str)
        ]
        redactor = ScanRedactionContext.from_scan(
            urls=[
                raw_url,
                str(getattr(capture, "requested_url", "") or ""),
                normalized_url,
                raw_final_url,
                *chain_urls,
            ],
            text_blobs=[capture.html, capture.dom, raw_dialogs, raw_opened_pages, *raw_qr_urls],
        )

        final_url = redactor.redact_url(raw_final_url)

        qr_codes = [
            {**q, "text": redactor.redact_url(q["text"])} if (q.get("type") == "url" and q.get("text")) else dict(q)
            for q in raw_qr_codes
        ]

        screenshot_blocked = redactor.has_primary_secrets()
        if screenshot_blocked:
            screenshot_url = None
            effective_screenshot_sha256 = "REDACTED_FOR_PRIVACY"
        else:
            screenshot_url = await asyncio.to_thread(
                self.store.save_screenshot,
                case_id,
                capture.screenshot_png,
                sync_supabase=False,
            )
            effective_screenshot_sha256 = capture.screenshot_sha256
        await asyncio.to_thread(self.store.save_html, case_id, redactor.redact_text(capture.html))

        redacted_dom = redactor.redact_obj(capture.dom)
        dialogs = redactor.redact_obj(raw_dialogs)
        opened_pages = [
            {**redactor.redact_obj(p), "url": redactor.redact_url(p.get("url", ""))}
            for p in raw_opened_pages
        ]
        qr_codes = redactor.redact_obj(qr_codes)

        layer1 = _map_layer1(redactor.redact_obj(tier1_raw))
        layer2 = _map_layer2(redactor.redact_obj(tier2_raw), allowlisted=layer1["is_allowlisted"])
        layer3 = _extract_preliminary_layer3(
            redacted_dom,
            host=final_host,
            tier1=redactor.redact_obj(tier1_raw),
            tier3_raw=redactor.redact_obj(tier3_raw),
            qr_codes=qr_codes,
        )
        layer3["biometric_bbox"] = tier3_raw.get("biometric_bbox")
        signals = redactor.redact_obj({
            "layer1_lexical": layer1,
            "layer2_visual": layer2,
            "layer3_intention": layer3,
        })

        # Step 5: 3-Tier Decision Layer
        decision = build_contract_decision(tier1_raw, tier2_raw, tier3_raw)

        # Step 6: Canonical SHA-256 & Grounded Summary (Gemini + template fallback)
        sha256_hash = compute_canonical_sha256(
            final_url=final_url,
            scanned_at=scanned_at,
            screenshot_sha256=effective_screenshot_sha256,
            signals=signals,
        )
        page_text = str((redacted_dom or {}).get("text_excerpt") or "")
        meta_desc = str((redacted_dom or {}).get("meta_description") or "")
        injection_detected = bool(
            _INJECTION_RE.search(page_text)
            or _INJECTION_RE.search(meta_desc)
            or _INJECTION_RE.search(capture.html or "")
        )

        summary_input = redactor.redact_obj({
            "url": sanitized_input_url,
            "final_url": final_url,
            "verdict": {
                "label": "IMPOSTOR" if decision["verdict"] == "IMPOSTOR_SUSPECTED" else ("ABSTAIN" if decision["verdict"] == "ABSTAIN_NEEDS_REVIEW" else "BENIGN"),
                "risk_score": decision["risk_score"],
                "confidence": decision["confidence"],
                "policy": decision["triggered_rules"][0] if decision["triggered_rules"] else "",
                "tier_scores": {
                    "tier1": tier1_raw.get("score", 0),
                    "tier2": tier2_raw.get("score", 0),
                    "tier3": tier3_raw.get("score", 0),
                },
                "brand_match": tier2_raw.get("brand_match") or tier1_raw.get("brand_match"),
            },
            "tier1": tier1_raw,
            "tier2": tier2_raw,
            "tier3": tier3_raw,
            "dom": redacted_dom,
        })
        summary_out = redactor.redact_obj(await self.summary_gen.summarize(summary_input))

        bullets = [
            f"Tầng 1 (Lexical): điểm {layer1['baseline_score']}, từ khóa: {', '.join(layer1['suspicious_keywords']) or 'không có'}.",
            (
                f"Tầng 2 (Visual): khớp logo {layer2['detected_brand']} ({layer2['visual_similarity']})."
                if layer2["detected_brand"]
                else "Tầng 2 (Visual): chưa phát hiện logo thương hiệu vượt ngưỡng."
            ),
            (
                f"Tầng 3 (Intention): phát hiện form nhạy cảm ({', '.join(layer3['sensitive_fields']) or 'credential'})."
                if layer3["has_credential_form"]
                else "Tầng 3 (Intention): chưa phát hiện biểu mẫu thu thập OTP/PIN/CCCD."
            ),
        ]
        if injection_detected:
            bullets.append("Phát hiện chuỗi chỉ thị nghi ngờ Prompt Injection trong HTML — đã vô hiệu hóa.")
        if layer3.get("has_modal"):
            bullets.append(
                "Phát hiện hộp thoại/modal nổi trên trang"
                + (" có chứa biểu mẫu nhạy cảm." if layer3.get("modal_credential_form") else ".")
            )
        if qr_codes:
            bullets.append(
                f"Giải mã được {len(qr_codes)} mã QR trên ảnh chụp (đích: {', '.join(q['text'][:80] for q in qr_codes)})."
            )
        if dialogs:
            bullets.append(f"Ghi nhận {len(dialogs)} hộp thoại trình duyệt (alert/confirm) tự bật.")
        if opened_pages:
            bullets.append(f"Ghi nhận {len(opened_pages)} tab/cửa sổ mới tự mở ({opened_pages[0]['url']}).")
        if screenshot_blocked:
            bullets.append(
                "Ảnh chụp màn hình không được lưu để bảo vệ quyền riêng tư do URL chứa giá trị nhạy cảm."
            )
        bullets = redactor.redact_obj(bullets)

        action_map = {
            "IMPOSTOR_SUSPECTED": "Chuyển chuyên viên SecOps xác nhận cảnh báo sớm và lập hồ sơ yêu cầu chặn tên miền.",
            "ABSTAIN_NEEDS_REVIEW": "Chuyển hàng đợi SecOps xác minh thủ công trước khi ra quyết định.",
            "BENIGN": "Không cần gỡ trang; đánh dấu Không phải mạo danh (MARKED_BENIGN) nếu cần xác nhận.",
        }
        evidence_summary = {
            "summary_vi": summary_out["text"],
            "evidence_bullets": bullets,
            "recommended_action": action_map[decision["verdict"]],
            "sha256_hash": sha256_hash,
            "prompt_injection_detected": injection_detected,
        }

        raw_chain = capture.redirect_chain or []
        redirect_chain = [
            redactor.redact_url(item["url"] if isinstance(item, dict) else str(item))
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
        matched_brand_obj = tier2_raw.get("brand_match") or tier1_raw.get("brand_match") or {}
        matched_brand_id = str(matched_brand_obj.get("brand_id") or "").strip().lower()
        ref_dir = Path(__file__).resolve().parent.parent / "data" / "reference_brands"
        official_reference_url = (
            f"/api/v1/brands/{matched_brand_id}/reference"
            if matched_brand_id and any((ref_dir / f"{matched_brand_id}{ext}").is_file() for ext in (".png", ".jpg", ".webp"))
            else None
        )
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
                "screenshot_url": screenshot_url,
                "official_reference_url": official_reference_url,
                "capture_ms": int(capture.timings.get("sandbox_ms", 0)),
                "dialogs": dialogs,
                "opened_pages": opened_pages,
                "qr_codes": qr_codes,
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
        cache_ttl = 0 if has_fragment else 15
        # Upsert scan_cases row before returning 200 OK so /cases & /review see it immediately.
        # Only the heavy PNG upload + screenshot_url PATCH runs in the background.
        await asyncio.to_thread(self.store.save_case, result, cache_ttl, sync_supabase=True)
        if not screenshot_blocked and self.store.supabase_enabled:
            self._spawn_bg(
                asyncio.to_thread(
                    self.store.upload_and_patch_screenshot_url,
                    case_id,
                    capture.screenshot_png,
                )
            )
        return result

    async def _failed_capture_result(
        self,
        *,
        case_id: str,
        scanned_at: str,
        input_url: str,
        source: str,
        capture_status: str,
        reason: str,
        capture_ms: int,
        ttl_minutes: float = 0.5,
    ) -> dict:
        reason = ScanRedactionContext.from_scan(urls=[input_url, reason], text_blobs=[reason]).redact_text(reason)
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
        await asyncio.to_thread(self.store.save_case, result, ttl_minutes, sync_supabase=True)
        return result
