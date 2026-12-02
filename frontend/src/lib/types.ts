export type Verdict = "IMPOSTOR_SUSPECTED" | "ABSTAIN_NEEDS_REVIEW" | "BENIGN";
export type CaptureStatus = "OK" | "BLOCKED_SSRF" | "TIMEOUT" | "UNREACHABLE";
export type ReviewStatus =
  | "PENDING"
  | "CONFIRMED_IMPOSTOR"
  | "MARKED_BENIGN"
  | "FOLLOW_UP";
export type ScanSource =
  | "QUICK_CHECK"
  | "CT_LOGS"
  | "CSKH_REPORT"
  | "QR_GATEWAY"
  | "THREAT_INTEL";

export interface BoundingBox {
  x: number;
  y: number;
  w: number;
  h: number;
  label: string;
  confidence: number;
}

export interface Layer1Lexical {
  registered_domain: string | null;
  is_allowlisted: boolean;
  matched_brand_lexical: string | null;
  typosquat_similarity: number;
  homograph_detected: boolean;
  suspicious_keywords: string[];
  suspicious_tld: boolean;
  baseline_score: number;
  baseline_verdict: Verdict;
}

export interface Layer2Visual {
  detected_brand: string | null;
  visual_similarity: number;
  brand_domain_mismatch: boolean;
  matched_reference: string | null;
  logo_bbox: BoundingBox | null;
  visual_latency_ms: number;
}

export interface Layer3Intention {
  has_credential_form: boolean;
  sensitive_fields: string[];
  external_form_action: boolean;
  urgency_cues: string[];
  intention_score: number;
  form_bbox: BoundingBox | null;
  biometric_bbox?: BoundingBox | null;
}

export interface ScanCapture {
  status: CaptureStatus;
  final_url: string | null;
  redirect_chain: string[];
  http_status: number | null;
  tls_valid: boolean;
  tls_issuer: string | null;
  screenshot_url: string | null;
  official_reference_url: string | null;
  capture_ms: number;
}

export interface ScanDecision {
  verdict: Verdict;
  risk_score: number;
  calibrated_prob: number;
  confidence: number;
  abstain_reason: string | null;
  triggered_rules: string[];
}

export interface EvidenceSummary {
  summary_vi: string;
  evidence_bullets: string[];
  recommended_action: string;
  sha256_hash: string;
  prompt_injection_detected: boolean;
}

export interface CaseReview {
  status: ReviewStatus;
  analyst_note: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
}

export interface ScanResult {
  case_id: string;
  scanned_at: string;
  input_url: string;
  source: ScanSource;
  capture: ScanCapture;
  signals: {
    layer1_lexical: Layer1Lexical;
    layer2_visual: Layer2Visual;
    layer3_intention: Layer3Intention;
  };
  decision: ScanDecision;
  evidence_summary: EvidenceSummary;
  review: CaseReview;
}

export interface QuickSamplePill {
  id: string;
  label: string;
  url: string;
  expected_verdict: Verdict;
  category: string;
  user_tag: string;
}

export interface CasesListResponse {
  total: number;
  limit: number;
  offset: number;
  summary_counts: {
    IMPOSTOR_SUSPECTED: number;
    ABSTAIN_NEEDS_REVIEW: number;
    BENIGN: number;
  };
  items: ScanResult[];
}

export interface BenchmarkMetricSet {
  name: string;
  precision_at_k: number | null;
  recall: number;
  threat_coverage_recall?: number;
  false_takedown_risk: number;
  abstain_rate: number;
  median_latency_ms: number;
}

export interface BenchmarkSlice {
  label: string;
  scope_note: string;
  sample_count: number;
  impostor_count: number;
  benign_count: number;
  ambiguous_count: number;
  baseline_lexical: Omit<BenchmarkMetricSet, "name">;
  brandshield_multimodal: Omit<BenchmarkMetricSet, "name">;
}

export interface FailureCase {
  sample_id: string;
  scenario: string;
  true_label: string;
  predicted_verdict: Verdict;
  root_cause: string;
  mitigation: string;
}

export interface BenchmarkFoldSummary {
  fold: number;
  samples: number;
  domain_groups: number;
  false_takedown_risk: number;
  threat_coverage_recall: number;
  abstain_rate: number;
}

export interface BenchmarkReport {
  generated_at: string;
  is_mock_preview: boolean;
  dataset_summary: {
    total_samples: number;
    visual_evaluated_samples?: number;
    impostor_count: number;
    benign_count: number;
    ambiguous_count: number;
    cross_domain_public_count?: number;
    vn_fintech_stress_count?: number;
    vn_official_control_count?: number;
    vn_hard_negative_count?: number;
    vn_mock_sites_count?: number;
    vn_visual_evaluated_count?: number;
    tier3_model?: string;
    split_strategy: string;
  };
  metrics_comparison: {
    baseline_lexical: BenchmarkMetricSet;
    brandshield_multimodal: BenchmarkMetricSet;
  };
  slices?: {
    cross_domain_public_split?: BenchmarkSlice;
    vn_fintech_hard_negative_stress_test?: BenchmarkSlice;
  };
  group_kfold?: {
    n_splits: number;
    unique_domain_groups: number;
    duplicate_groups_enforced?: string[];
    folds: BenchmarkFoldSummary[];
  };
  failure_cases: FailureCase[];
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  chromium_ready: boolean;
  onnx_ready: boolean;
  uptime_sec: number;
}

export interface ScanRequest {
  url: string;
  source?: ScanSource;
  force_rescan?: boolean;
}

export interface ReviewPatchRequest {
  status: ReviewStatus;
  analyst_note: string;
  reviewed_by: string;
}
