"use client";

import { useState } from "react";
import {
  AlertTriangle,
  Check,
  Copy,
  Layers,
  Lock,
  ShieldCheck,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { ScanResult } from "@/lib/types";

const HIGH_RISK_FIELD_LABELS: Record<string, string> = {
  phone: "Số điện thoại",
  otp_6_digits: "OTP 6 số",
  pin_6_digits: "PIN 6 số",
  password: "Mật khẩu",
  cccd: "CCCD",
  card: "Thẻ thanh toán",
};

function ScoreBar({
  label,
  value01,
  tone,
}: {
  label: string;
  value01: number;
  tone: "danger" | "amber" | "safe" | "accent";
}) {
  const pct = Math.round(Math.min(1, Math.max(0, value01)) * 100);
  const barColor =
    tone === "danger"
      ? "var(--bs-imp-dot)"
      : tone === "amber"
        ? "var(--bs-abs-dot)"
        : tone === "safe"
          ? "var(--bs-ben-dot)"
          : "var(--bs-accent)";

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-[12px]">
        <span className="font-medium bs-ink">{label}</span>
        <span className="font-mono-tech font-semibold bs-ink">{pct}%</span>
      </div>
      <div
        className="h-2 w-full overflow-hidden rounded-full bs-panel"
        role="progressbar"
        aria-label={label}
        aria-valuenow={pct}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className="h-full rounded-full transition-all duration-300"
          style={{ width: `${pct}%`, backgroundColor: barColor }}
        />
      </div>
    </div>
  );
}

export function AiTierBreakdown({ item }: { item: ScanResult }) {
  const [copiedHash, setCopiedHash] = useState(false);

  const { decision, signals, evidence_summary } = item;
  const { layer1_lexical: l1, layer2_visual: l2, layer3_intention: l3 } = signals;

  const isHighRiskFinancialForm =
    l3.has_credential_form &&
    l3.sensitive_fields.some((f) =>
      ["otp_6_digits", "pin_6_digits", "cccd", "card", "password"].includes(f)
    );

  const l1Tone =
    l1.baseline_score >= 0.7
      ? "danger"
      : l1.baseline_score >= 0.4
        ? "amber"
        : "safe";
  const l2Tone =
    l2.brand_domain_mismatch && decision.verdict !== "BENIGN"
      ? l2.visual_similarity >= 0.8
        ? "danger"
        : "amber"
      : l2.visual_similarity >= 0.7 && decision.verdict === "ABSTAIN_NEEDS_REVIEW"
        ? "amber"
        : "safe";
  const l3Tone =
    l3.intention_score >= 0.7
      ? "danger"
      : l3.intention_score >= 0.35
        ? "amber"
        : "safe";
  const overallTone =
    decision.verdict === "IMPOSTOR_SUSPECTED"
      ? "danger"
      : decision.verdict === "ABSTAIN_NEEDS_REVIEW"
        ? "amber"
        : "safe";

  const baselineDeltaLabel =
    l1.baseline_verdict === "BENIGN" && decision.verdict === "IMPOSTOR_SUSPECTED"
      ? "Baseline bỏ sót -> BrandShield bắt"
      : l1.baseline_verdict === "IMPOSTOR_SUSPECTED" && decision.verdict === "BENIGN"
        ? "Baseline báo nhầm -> BrandShield loại trừ"
        : null;

  const handleCopyHash = async () => {
    try {
      await navigator.clipboard.writeText(evidence_summary.sha256_hash);
      setCopiedHash(true);
      setTimeout(() => setCopiedHash(false), 1800);
    } catch {
      // Clipboard unavailable in restricted context
    }
  };

  return (
    <Card>
      <CardHeader className="border-b bs-border pb-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <CardTitle className="flex items-center gap-2 text-[14px]">
            <Layers className="h-4 w-4 bs-muted" aria-hidden="true" />
            <span>Phân rã Điểm số 3 Tầng AI &amp; Cổng Abstain</span>
          </CardTitle>
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-mono-tech text-[12px] bs-muted">
              Calibrated Prob:{" "}
              <strong className="bs-ink">{decision.calibrated_prob.toFixed(3)}</strong>
            </span>
            <span className="font-mono-tech text-[13px] font-semibold bs-ink">
              Risk {decision.risk_score.toFixed(1)}/100
            </span>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4 pt-4 text-[13px]">
        {/* Overall Risk Progress Bar + Triggered Rules */}
        <div className="space-y-2 rounded-[6px] border bs-border bs-panel p-3">
          <ScoreBar
            label="Điểm hợp nhất (Risk Score / 100)"
            value01={decision.risk_score / 100}
            tone={overallTone}
          />
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            <span className="text-[11px] bs-muted">Luật kích hoạt:</span>
            {decision.triggered_rules.map((rule) => (
              <Badge key={rule} variant="muted" className="font-mono-tech text-[10px]">
                {rule}
              </Badge>
            ))}
          </div>
        </div>

        {/* Abstain Gate Callout */}
        {decision.verdict === "ABSTAIN_NEEDS_REVIEW" && decision.abstain_reason && (
          <div className="flex items-start gap-2.5 rounded-[6px] border bs-badge-abs p-3 text-[12px]">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <div className="space-y-0.5">
              <div className="font-semibold">
                Cổng Abstain kích hoạt — Tạm giữ chuyển chuyên viên xác minh
              </div>
              <p className="opacity-90">{decision.abstain_reason}</p>
            </div>
          </div>
        )}

        {/* 3 Tier Bars */}
        <div className="grid gap-3 md:grid-cols-3">
          {/* Tier 1 */}
          <div className="space-y-2 rounded-[6px] border bs-border bs-panel p-3">
            <ScoreBar
              label="Tầng 1 · Lexical & Allowlist"
              value01={l1.baseline_score}
              tone={l1Tone}
            />
            <div className="space-y-1 text-[11px] bs-muted">
              <div>
                Allowlist MoMo:{" "}
                <strong className="bs-ink">
                  {l1.is_allowlisted ? "Có (Chính chủ)" : "Không"}
                </strong>
              </div>
              <div>
                Typosquat:{" "}
                <code className="font-mono-tech bs-ink">
                  {(l1.typosquat_similarity * 100).toFixed(0)}%
                </code>{" "}
                · Homograph:{" "}
                <strong className="bs-ink">
                  {l1.homograph_detected ? "Có" : "Không"}
                </strong>
              </div>
              <div>
                Từ khóa:{" "}
                <span className="font-mono-tech bs-ink">
                  {l1.suspicious_keywords.length
                    ? l1.suspicious_keywords.join(", ")
                    : "Không"}
                </span>
              </div>
              <div className="pt-0.5 text-[10px] opacity-90">
                Hybrid: Bổ trợ Tầng 0 Web Risk bằng Allowlist đối tác MoMo.
              </div>
            </div>
            {baselineDeltaLabel && (
              <Badge variant="default" className="text-[10px]">
                {baselineDeltaLabel}
              </Badge>
            )}
          </div>

          {/* Tier 2 */}
          <div className="space-y-2 rounded-[6px] border bs-border bs-panel p-3">
            <ScoreBar
              label="Tầng 2 · Visual Brand ONNX"
              value01={l2.visual_similarity}
              tone={l2Tone}
            />
            <div className="space-y-1 text-[11px] bs-muted">
              <div>
                Thương hiệu nhận diện:{" "}
                <strong className="bs-ink">{l2.detected_brand ?? "Không rõ"}</strong>
              </div>
              <div>
                Lệch tên miền:{" "}
                <strong className="bs-ink">
                  {l2.brand_domain_mismatch ? "Có (Ngoài Allowlist)" : "Không"}
                </strong>
              </div>
              <div>
                Độ trễ ONNX CPU:{" "}
                <code className="font-mono-tech bs-ink">{l2.visual_latency_ms}ms</code>
              </div>
              <div className="pt-0.5 text-[10px] opacity-90">
                Chú trọng logo vùng nhận diện chính, tránh bắt nhầm icon footer.
              </div>
            </div>
          </div>

          {/* Tier 3 */}
          <div className="space-y-2 rounded-[6px] border bs-border bs-panel p-3">
            <ScoreBar
              label="Tầng 3 · DOM Intention"
              value01={l3.intention_score}
              tone={l3Tone}
            />
            <div className="space-y-1 text-[11px] bs-muted">
              <div>
                Phân loại form:{" "}
                <strong className="bs-ink">
                  {isHighRiskFinancialForm
                    ? "High-Risk Financial Form"
                    : l3.has_credential_form
                      ? "Generic Login Form (Cần xem xét)"
                      : "Không có form tài chính"}
                </strong>
              </div>
              <div>
                Trường nhạy cảm:{" "}
                <span className="font-mono-tech bs-ink">
                  {l3.sensitive_fields.length
                    ? l3.sensitive_fields
                        .map((f) => HIGH_RISK_FIELD_LABELS[f] ?? f)
                        .join(", ")
                    : "Không phát hiện"}
                </span>
              </div>
              <div>
                Gửi ngoài domain:{" "}
                <strong className="bs-ink">
                  {l3.external_form_action ? "Có" : "Không"}
                </strong>
              </div>
              {l3.urgency_cues.length > 0 && (
                <div>
                  Hối thúc:{" "}
                  <span className="bs-ink">{l3.urgency_cues.join("; ")}</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Grounded Evidence Summary + SHA-256 */}
        <div className="grid gap-3 lg:grid-cols-3">
          <div className="space-y-2 rounded-[6px] border bs-border bs-panel p-3 lg:col-span-2">
            <div className="flex items-center gap-1.5 font-medium bs-ink">
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              <span>Tóm tắt bằng chứng có dẫn chứng (Grounded · LLM bị khóa verdict)</span>
            </div>
            <p className="leading-relaxed bs-muted">{evidence_summary.summary_vi}</p>
            <ul className="list-disc space-y-1 pl-4 text-[12px] bs-muted">
              {evidence_summary.evidence_bullets.map((b, idx) => (
                <li key={idx}>{b}</li>
              ))}
            </ul>
            <div className="border-t bs-border pt-2 text-[12px]">
              <span className="font-medium bs-ink">Khuyến nghị: </span>
              <span className="bs-muted">{evidence_summary.recommended_action}</span>
            </div>
          </div>

          <div className="flex flex-col justify-between gap-2 rounded-[6px] border bs-border bs-panel p-3">
            <div className="space-y-1.5">
              <div className="flex items-center gap-1.5 text-[12px] font-medium bs-ink">
                <Lock className="h-3.5 w-3.5 bs-muted" aria-hidden="true" />
                <span>Mã toàn vẹn Evidence (SHA-256)</span>
              </div>
              <p className="text-[11px] leading-relaxed bs-muted">
                Khóa toàn vẹn `final_url`, thời gian quét, ảnh chụp Sandbox và tín hiệu 3 tầng phục vụ Takedown / VNCERT.
              </p>
              <code className="font-mono-tech block break-all rounded-[4px] border bs-border bs-surface p-2 text-[11px] bs-ink">
                {evidence_summary.sha256_hash}
              </code>
            </div>

            <button
              type="button"
              onClick={handleCopyHash}
              className="bs-btn-secondary inline-flex h-8 w-full items-center justify-center gap-1.5 text-[12px]"
            >
              {copiedHash ? (
                <>
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Đã sao chép SHA-256</span>
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Sao chép mã SHA-256</span>
                </>
              )}
            </button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
