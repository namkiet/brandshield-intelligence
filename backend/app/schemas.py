from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

VerdictEnum = Literal["IMPOSTOR_SUSPECTED", "ABSTAIN_NEEDS_REVIEW", "BENIGN"]
CaptureStatusEnum = Literal["OK", "BLOCKED_SSRF", "TIMEOUT", "UNREACHABLE"]
ReviewStatusEnum = Literal[
    "PENDING", "CONFIRMED_IMPOSTOR", "MARKED_BENIGN", "FOLLOW_UP"
]
SourceEnum = Literal[
    "QUICK_CHECK", "CT_LOGS", "CSKH_REPORT", "QR_GATEWAY", "THREAT_INTEL"
]


class ScanRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    source: SourceEnum = "QUICK_CHECK"
    force_rescan: bool = False


class ReviewRequest(BaseModel):
    status: ReviewStatusEnum
    analyst_note: str = Field(default="", max_length=2000)
    reviewed_by: str = Field(
        default="secops-demo@brandshield.local", max_length=200
    )


class BoundingBox(BaseModel):
    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    w: float = Field(ge=0.0, le=1.0)
    h: float = Field(ge=0.0, le=1.0)
    label: str
    confidence: float = Field(ge=0.0, le=1.0)


class CaptureInfo(BaseModel):
    status: CaptureStatusEnum
    final_url: str | None = None
    redirect_chain: list[str] = Field(default_factory=list)
    http_status: int | None = None
    tls_valid: bool = False
    tls_issuer: str | None = None
    screenshot_url: str | None = None
    official_reference_url: str | None = None
    capture_ms: int = 0
    dialogs: list[dict] = Field(default_factory=list)
    opened_pages: list[dict] = Field(default_factory=list)
    qr_codes: list[dict] = Field(default_factory=list)


class Layer1Lexical(BaseModel):
    registered_domain: str | None = None
    is_allowlisted: bool = False
    matched_brand_lexical: str | None = None
    typosquat_similarity: float = 0.0
    homograph_detected: bool = False
    suspicious_keywords: list[str] = Field(default_factory=list)
    suspicious_tld: bool = False
    baseline_score: float = 0.0
    baseline_verdict: VerdictEnum = "BENIGN"


class Layer2Visual(BaseModel):
    detected_brand: str | None = None
    visual_similarity: float = 0.0
    brand_domain_mismatch: bool = False
    matched_reference: str | None = None
    logo_bbox: BoundingBox | None = None
    visual_latency_ms: int = 0


class Layer3Intention(BaseModel):
    has_credential_form: bool = False
    sensitive_fields: list[str] = Field(default_factory=list)
    external_form_action: bool = False
    urgency_cues: list[str] = Field(default_factory=list)
    intention_score: float = 0.0
    form_bbox: BoundingBox | None = None
    biometric_bbox: BoundingBox | None = None
    has_modal: bool = False
    modal_credential_form: bool = False
    qr_present: bool = False
    qr_urls: list[str] = Field(default_factory=list)


class Signals(BaseModel):
    layer1_lexical: Layer1Lexical
    layer2_visual: Layer2Visual
    layer3_intention: Layer3Intention


class Decision(BaseModel):
    verdict: VerdictEnum
    risk_score: float = Field(ge=0.0, le=100.0)
    calibrated_prob: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    abstain_reason: str | None = None
    triggered_rules: list[str] = Field(default_factory=list)


class EvidenceSummary(BaseModel):
    summary_vi: str
    evidence_bullets: list[str] = Field(default_factory=list)
    recommended_action: str
    sha256_hash: str
    prompt_injection_detected: bool = False


class ReviewInfo(BaseModel):
    status: ReviewStatusEnum = "PENDING"
    analyst_note: str = ""
    reviewed_by: str | None = None
    reviewed_at: str | None = None


class ScanResult(BaseModel):
    case_id: str
    scanned_at: str
    input_url: str
    source: SourceEnum = "QUICK_CHECK"
    capture: CaptureInfo
    signals: Signals
    decision: Decision
    evidence_summary: EvidenceSummary
    review: ReviewInfo
