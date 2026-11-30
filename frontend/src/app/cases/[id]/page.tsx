"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import {
  ArrowLeft,
  Check,
  Clock,
  Eye,
  EyeOff,
  Lock,
  ShieldAlert,
  XCircle,
} from "lucide-react";
import { useAppState } from "@/components/providers/app-provider";
import {
  ReviewStatusBadge,
  VerdictBadge,
} from "@/components/shared/verdict-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { reviewCase } from "@/lib/api";
import { SOURCE_META } from "@/lib/mock-data";
import type { BoundingBox, ReviewStatus } from "@/lib/types";
import { formatTimeUtc7, getDisplayUrl, parseUrlParts } from "@/lib/utils";

function BboxOverlay({
  bbox,
  color,
}: {
  bbox: BoundingBox | null;
  color: "red" | "amber";
}) {
  if (!bbox) return null;
  const stroke = color === "red" ? "#ef4444" : "#f59e0b";
  const bg =
    color === "red" ? "rgba(239, 68, 68, 0.14)" : "rgba(245, 158, 11, 0.14)";
  const pushLabelBelow = bbox.y < 0.06;

  return (
    <div
      style={{
        left: `${bbox.x * 100}%`,
        top: `${bbox.y * 100}%`,
        width: `${bbox.w * 100}%`,
        height: `${bbox.h * 100}%`,
        border: `2px solid ${stroke}`,
        backgroundColor: bg,
      }}
      className="pointer-events-none absolute rounded-[3px]"
    >
      <span
        style={{ backgroundColor: stroke }}
        className={`font-mono-tech absolute left-0 whitespace-nowrap rounded-[2px] px-1.5 py-0.5 text-[10px] font-semibold text-white ${
          pushLabelBelow ? "top-full mt-1" : "-top-5"
        }`}
      >
        {bbox.label} {Math.round(bbox.confidence * 100)}%
      </span>
    </div>
  );
}

export default function CaseDetailPage() {
  const params = useParams<{ id: string }>();
  const { cases, updateCaseReview } = useAppState();
  const item = cases.find((c) => c.case_id === params.id) ?? cases[0];

  const [showOverlay, setShowOverlay] = useState(true);
  const [note, setNote] = useState(item?.review.analyst_note ?? "");
  const [saving, setSaving] = useState(false);
  const [savedFeedback, setSavedFeedback] = useState<string | null>(null);

  if (!item) {
    return (
      <div className="space-y-4">
        <p className="text-[14px] bs-muted">Không tìm thấy hồ sơ yêu cầu.</p>
        <Button variant="secondary" asChild>
          <Link href="/cases">Quay lại hàng đợi SecOps</Link>
        </Button>
      </div>
    );
  }

  const handleDecision = async (status: ReviewStatus) => {
    setSaving(true);
    setSavedFeedback(null);
    const defaultNote =
      note.trim() ||
      (status === "CONFIRMED_IMPOSTOR"
        ? "Xác nhận giả mạo hệ sinh thái MoMo; kích hoạt chặn điểm chạm, nạp IOC Anti-Fraud & xuất Evidence Pack SHA-256."
        : status === "MARKED_BENIGN"
          ? "Không phải mạo danh — chưa phát hiện dấu hiệu giả mạo thương hiệu."
          : "Đưa vào danh sách theo dõi thêm.");
    try {
      await reviewCase(item.case_id, {
        status,
        analyst_note: defaultNote,
        reviewed_by: "secops-demo@brandshield.local",
      });
      updateCaseReview(item.case_id, status, defaultNote);
      setNote(defaultNote);
      setSavedFeedback(
        status === "CONFIRMED_IMPOSTOR"
          ? "Đã xác nhận giả mạo — sẵn sàng chặn nội bộ, nạp IOC Anti-Fraud & gửi Takedown."
          : status === "MARKED_BENIGN"
            ? "Đã đánh dấu 'Không phải mạo danh' để chống False Takedown."
            : "Đã chuyển trạng thái 'Theo dõi thêm'."
      );
    } finally {
      setSaving(false);
    }
  };

  const { layer1_lexical: l1, layer2_visual: l2, layer3_intention: l3 } =
    item.signals;

  return (
    <div className="space-y-5 bs-enter">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b bs-border pb-4">
        <div className="space-y-1">
          <Link
            href="/cases"
            className="inline-flex items-center gap-1.5 text-[12px] bs-muted hover:text-[var(--bs-ink)]"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Quay lại SecOps Triage Workspace</span>
          </Link>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-mono-tech text-[20px] font-semibold bs-ink">
              {item.case_id}
            </h1>
            <VerdictBadge verdict={item.decision.verdict} mode="secops" />
            <ReviewStatusBadge status={item.review.status} />
            <Badge
              variant="muted"
              className="font-mono-tech text-[11px]"
              title={SOURCE_META[item.source]?.description}
            >
              {item.source}
            </Badge>
          </div>
          <p className="font-mono-tech break-all text-[12px] bs-muted">
            {getDisplayUrl(item.input_url)}
            {getDisplayUrl(item.input_url) !== item.input_url && (
              <span className="ml-2 opacity-75">(Live: {item.input_url})</span>
            )}
            {" · "}Quét lúc {formatTimeUtc7(item.scanned_at)}
          </p>
        </div>

        <Button
          type="button"
          variant="secondary"
          size="sm"
          onClick={() => setShowOverlay((v) => !v)}
        >
          {showOverlay ? (
            <EyeOff className="h-3.5 w-3.5" aria-hidden="true" />
          ) : (
            <Eye className="h-3.5 w-3.5" aria-hidden="true" />
          )}
          <span>{showOverlay ? "Ẩn Bounding Box" : "Hiện Bounding Box"}</span>
        </Button>
      </div>

      {item.evidence_summary.prompt_injection_detected && (
        <div className="flex items-center gap-2 rounded-[6px] border bs-badge-imp px-4 py-2.5 text-[13px]">
          <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Phát hiện nỗ lực <strong>Prompt Injection</strong> trong DOM ẩn nhưng đã bị vô hiệu hóa — LLM bị khóa quyền ghi đè <code className="font-mono-tech">verdict</code>.
          </span>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center justify-between text-[13px]">
              <span>Ảnh chụp Sandbox (1280×720 · Chuẩn hóa 0..1)</span>
              <span className="font-mono-tech text-[11px] bs-muted">
                HTTP {item.capture.http_status ?? "—"} · {item.capture.capture_ms}ms
              </span>
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="relative aspect-video w-full overflow-hidden rounded-[6px] border bs-border bs-panel">
              <div className="flex h-full w-full flex-col items-center justify-center gap-1 p-6 text-center">
                <span className="font-mono-tech text-[11px] bs-muted">
                  Khung xem trước Sandbox (K2.1 sẽ gắn ảnh chụp Playwright thật)
                </span>
                <span className="font-mono-tech text-[12px] bs-ink">
                  {parseUrlParts(item.input_url).host}
                </span>
                <span className="text-[11px] bs-muted">
                  TLS: {item.capture.tls_valid ? item.capture.tls_issuer ?? "Valid" : "Invalid"}
                </span>
              </div>
              {showOverlay && (
                <>
                  <BboxOverlay bbox={l2.logo_bbox} color="red" />
                  <BboxOverlay bbox={l3.form_bbox} color="amber" />
                  {l3.biometric_bbox && <BboxOverlay bbox={l3.biometric_bbox} color="red" />}
                </>
              )}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center justify-between text-[13px]">
              <span>Phân rã 3 Tầng AI & Bằng chứng SHA-256</span>
              <span className="font-mono-tech text-[13px] font-semibold bs-ink">
                Risk {item.decision.risk_score.toFixed(1)}/100
              </span>
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-[13px]">
            <div className="grid gap-2 sm:grid-cols-3">
              <div className="rounded-[6px] bs-panel p-2.5">
                <div className="text-[11px] bs-muted">Tầng 1 · Lexical</div>
                <div className="font-mono-tech mt-0.5 text-[15px] font-semibold bs-ink">
                  {(l1.baseline_score * 100).toFixed(0)}%
                </div>
                <div className="text-[11px] bs-muted">
                  Allowlist: {l1.is_allowlisted ? "Có" : "Không"}
                </div>
              </div>
              <div className="rounded-[6px] bs-panel p-2.5">
                <div className="text-[11px] bs-muted">Tầng 2 · Visual ONNX</div>
                <div className="font-mono-tech mt-0.5 text-[15px] font-semibold bs-ink">
                  {(l2.visual_similarity * 100).toFixed(0)}%
                </div>
                <div className="text-[11px] bs-muted">
                  {l2.detected_brand ?? "Không rõ"}
                </div>
              </div>
              <div className="rounded-[6px] bs-panel p-2.5">
                <div className="text-[11px] bs-muted">Tầng 3 · DOM Form</div>
                <div className="font-mono-tech mt-0.5 text-[15px] font-semibold bs-ink">
                  {(l3.intention_score * 100).toFixed(0)}%
                </div>
                <div className="text-[11px] bs-muted">
                  {l3.sensitive_fields.length
                    ? l3.sensitive_fields.join(", ")
                    : "Không có form tài chính"}
                </div>
              </div>
            </div>

            <div className="rounded-[6px] bs-panel p-3">
              <div className="font-medium bs-ink">Tóm tắt bằng chứng (Grounded)</div>
              <p className="mt-1 leading-relaxed bs-muted">
                {item.evidence_summary.summary_vi}
              </p>
              <ul className="mt-2 list-disc space-y-1 pl-4 text-[12px] bs-muted">
                {item.evidence_summary.evidence_bullets.map((b, idx) => (
                  <li key={idx}>{b}</li>
                ))}
              </ul>
            </div>

            <div className="flex items-center gap-2 rounded-[6px] border bs-border px-3 py-2 text-[11px]">
              <Lock className="h-3.5 w-3.5 shrink-0 bs-muted" aria-hidden="true" />
              <span className="bs-muted">SHA-256:</span>
              <code className="font-mono-tech truncate bs-ink">
                {item.evidence_summary.sha256_hash}
              </code>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="pb-2">
          <CardTitle>Phê duyệt Human-in-the-Loop (Chuyên viên SecOps)</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <Textarea
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="Ghi chú thẩm định của chuyên viên (ví dụ: đối chiếu Allowlist đối tác MoMo hoặc mẫu chiến dịch OTP)..."
            aria-label="Ghi chú thẩm định SecOps"
          />
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              type="button"
              variant="default"
              disabled={saving}
              onClick={() => handleDecision("CONFIRMED_IMPOSTOR")}
            >
              <Check className="h-4 w-4" aria-hidden="true" />
              <span>Xác nhận giả mạo</span>
            </Button>
            <Button
              type="button"
              variant="secondary"
              disabled={saving}
              onClick={() => handleDecision("MARKED_BENIGN")}
            >
              <XCircle className="h-4 w-4" aria-hidden="true" />
              <span>Không phải mạo danh</span>
            </Button>
            <Button
              type="button"
              variant="outline"
              disabled={saving}
              onClick={() => handleDecision("FOLLOW_UP")}
            >
              <Clock className="h-4 w-4" aria-hidden="true" />
              <span>Theo dõi thêm</span>
            </Button>
          </div>
          {savedFeedback && (
            <p role="status" className="text-[12px] bs-ink">
              {savedFeedback}
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
