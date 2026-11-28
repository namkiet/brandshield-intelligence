"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  BellRing,
  Check,
  Clock,
  FileKey2,
  Network,
  ShieldAlert,
  ShieldBan,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { AiTierBreakdown } from "@/components/cases/ai-tier-breakdown";
import { VisualEvidenceViewer } from "@/components/cases/visual-evidence-viewer";
import { useAppState } from "@/components/providers/app-provider";
import {
  ReviewStatusBadge,
  VerdictBadge,
} from "@/components/shared/verdict-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { USE_MOCK, getCases, reviewCase } from "@/lib/api";
import { SOURCE_META } from "@/lib/mock-data";
import type { ReviewStatus, ScanResult } from "@/lib/types";
import { formatTimeUtc7, getDisplayUrl, inspectUrlSanitization } from "@/lib/utils";

const RESPONSE_PLAYBOOK = [
  {
    id: "momo_touchpoints",
    icon: ShieldBan,
    title: "1. Chặn tại điểm chạm MoMo",
    detail:
      "Đưa tên miền vào Blocklist nội bộ cho Camera QR (Quishing), WebView/Mini App và luồng chuyển hướng đối tác.",
  },
  {
    id: "antifraud_ioc",
    icon: Network,
    title: "2. Nạp IOC nuôi Anti-Fraud / Graph Network",
    detail:
      "Bổ trợ thượng nguồn trước giao dịch: đồng bộ domain, mẫu kịch bản OTP/CCCD/PayLater để kích hoạt cảnh báo & chặn ATO.",
  },
  {
    id: "evidence_takedown",
    icon: FileKey2,
    title: "3. Evidence Pack SHA-256 -> Takedown & Safe Browsing",
    detail:
      "Khóa toàn vẹn SHA-256 gửi Registrar/Cloudflare gỡ trang và đẩy Google Safe Browsing / VNCERT để trình duyệt ngoài tự chặn (xuất PDF/JSON ở K2.2).",
  },
  {
    id: "early_comms",
    icon: BellRing,
    title: "4. Cảnh báo Truyền thông & CSKH sớm",
    detail:
      "Chuyển ảnh chụp Bounding Box & dấu hiệu nhận diện cho Truyền thông/CSKH phát cảnh báo cộng đồng khi phát hiện chiến dịch lớn.",
  },
];

function CaseDetailContent({ item }: { item: ScanResult }) {
  const { updateCaseReview } = useAppState();
  const [note, setNote] = useState(item.review.analyst_note ?? "");
  const [saving, setSaving] = useState(false);
  const [savedFeedback, setSavedFeedback] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  const sanitization = inspectUrlSanitization(
    item.input_url,
    item.capture.final_url
  );
  const isConfirmedImpostor = item.review.status === "CONFIRMED_IMPOSTOR";
  const showPlaybookHighlight =
    isConfirmedImpostor || item.decision.verdict === "IMPOSTOR_SUSPECTED";

  const handleDecision = async (status: ReviewStatus) => {
    setSaving(true);
    setSavedFeedback(null);
    setSaveError(null);
    const defaultNote =
      note.trim() ||
      (status === "CONFIRMED_IMPOSTOR"
        ? "Xác nhận giả mạo hệ sinh thái MoMo; kích hoạt chặn điểm chạm, nạp IOC Anti-Fraud & chuẩn bị Evidence Pack SHA-256."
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
          ? "Đã xác nhận giả mạo — sẵn sàng kích hoạt 4 hành động chặn điểm chạm, nạp IOC Anti-Fraud, gửi Takedown & cảnh báo sớm."
          : status === "MARKED_BENIGN"
            ? "Đã đánh dấu 'Không phải mạo danh' (Chưa phát hiện dấu hiệu giả mạo thương hiệu) để chống False Takedown."
            : "Đã chuyển trạng thái 'Theo dõi thêm'."
      );
    } catch (err) {
      setSaveError(
        err instanceof Error ? err.message : "Không thể cập nhật trạng thái duyệt."
      );
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5 bs-enter">
      {/* Header & Positioning Compliance Strip */}
      <div className="flex flex-col justify-between gap-3 border-b bs-border pb-4 lg:flex-row lg:items-end">
        <div className="space-y-1.5">
          <Link
            href="/cases"
            className="inline-flex items-center gap-1.5 text-[12px] bs-muted hover:text-[var(--bs-ink)]"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Quay lại SecOps Triage Workspace</span>
          </Link>

          <div className="flex flex-wrap items-center gap-2">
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
          <p className="text-[11px] bs-muted">
            Nguồn hợp pháp:{" "}
            <strong className="bs-ink">
              {SOURCE_META[item.source]?.label ?? item.source}
            </strong>{" "}
            — {SOURCE_META[item.source]?.description}. Tuân thủ OS Sandbox (không đọc SMS/Zalo hay trình duyệt ngoài).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="default" className="text-[11px]">
            MoMo Ecosystem Only
          </Badge>
          <Badge variant="muted" className="font-mono-tech text-[11px]">
            Sandbox Stateless · SSRF Guard
          </Badge>
          <Badge
            variant="muted"
            className="font-mono-tech text-[11px]"
            title="Che/hash query params nhạy cảm (?phone=, ?token=, ?otp=) theo Nghị định 13/2023/NĐ-CP"
          >
            NĐ 13/2023:{" "}
            {sanitization.hasRedactedToken
              ? "Đã che PII query"
              : sanitization.sensitiveKeys.length > 0
                ? `Phát hiện ${sanitization.sensitiveKeys.join(", ")} (Sanitize khi lưu)`
                : "URL Query Sanitized"}
          </Badge>
        </div>
      </div>

      {/* Prompt Injection Neutralized Alert */}
      {item.evidence_summary.prompt_injection_detected && (
        <div className="flex items-center gap-2 rounded-[6px] border bs-badge-imp px-4 py-2.5 text-[13px]">
          <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Phát hiện nỗ lực <strong>Prompt Injection</strong> trong DOM ẩn nhưng đã bị vô hiệu hóa — LLM bị khóa quyền ghi đè{" "}
            <code className="font-mono-tech">verdict</code>.
          </span>
        </div>
      )}

      {/* Legal-safe BENIGN disclaimer */}
      {item.decision.verdict === "BENIGN" && (
        <div className="flex items-center gap-2 rounded-[6px] border bs-badge-ben px-4 py-2.5 text-[12px]">
          <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <strong>Chưa phát hiện dấu hiệu giả mạo thương hiệu</strong> (No Brand Impersonation Signal) — kết luận này không đồng nghĩa bảo chứng an toàn tuyệt đối.
          </span>
        </div>
      )}

      {/* Side-by-Side Visual Evidence & Normalized Bounding Boxes */}
      <VisualEvidenceViewer item={item} />

      {/* 3-Tier AI Score Breakdown + Abstain + Grounded Evidence + SHA-256 */}
      <AiTierBreakdown item={item} />

      {/* Human-in-the-Loop Approval & 4-Step Actionable Response Playbook */}
      <Card>
        <CardHeader className="border-b bs-border pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <CardTitle className="text-[14px]">
              Phê duyệt Human-in-the-Loop &amp; Playbook Phản ứng (Chuyên viên SecOps)
            </CardTitle>
            {item.review.reviewed_at && (
              <span className="font-mono-tech text-[11px] bs-muted">
                Duyệt bởi {item.review.reviewed_by ?? "secops-demo"} lúc{" "}
                {formatTimeUtc7(item.review.reviewed_at)}
              </span>
            )}
          </div>
        </CardHeader>

        <CardContent className="space-y-4 pt-4">
          <div className="space-y-3">
            <Textarea
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Ghi chú thẩm định của chuyên viên (ví dụ: đối chiếu Allowlist đối tác MoMo hoặc mẫu chiến dịch OTP/PayLater)..."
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
              <p role="status" className="text-[12px] font-medium bs-ink">
                {savedFeedback}
              </p>
            )}
            {saveError && (
              <p
                role="alert"
                className="text-[12px]"
                style={{ color: "var(--bs-imp-ink)" }}
              >
                {saveError}
              </p>
            )}
          </div>

          <div className="space-y-2 border-t bs-border pt-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-[12px] font-semibold bs-ink">
                4 Hành động thực thi sau khi chuyên viên bấm Xác nhận giả mạo
              </div>
              <Badge
                variant={isConfirmedImpostor ? "impostor" : "muted"}
                className="text-[10px]"
              >
                {isConfirmedImpostor
                  ? "Đã kích hoạt luồng xử lý"
                  : showPlaybookHighlight
                    ? "Chờ chuyên viên Confirm 1-click"
                    : "Không kích hoạt chặn nếu Không phải mạo danh"}
              </Badge>
            </div>

            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {RESPONSE_PLAYBOOK.map((step) => {
                const Icon = step.icon;
                return (
                  <div
                    key={step.id}
                    className={`rounded-[6px] border p-3 text-[12px] ${
                      isConfirmedImpostor
                        ? "bs-badge-imp"
                        : "bs-border bs-panel"
                    }`}
                  >
                    <div className="flex items-center gap-1.5 font-medium bs-ink">
                      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      <span>{step.title}</span>
                    </div>
                    <p className="mt-1.5 text-[11px] leading-relaxed bs-muted">
                      {step.detail}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default function CaseDetailPage() {
  const params = useParams<{ id: string }>();
  const { cases, upsertCase } = useAppState();
  const matched = cases.find((c) => c.case_id === params.id);
  const [loadingRemote, setLoadingRemote] = useState(false);
  const [checkedRemote, setCheckedRemote] = useState(false);

  useEffect(() => {
    if (matched || USE_MOCK || checkedRemote) return;
    let cancelled = false;
    setLoadingRemote(true);
    getCases({ limit: 100 })
      .then((res) => {
        if (cancelled) return;
        for (const c of res.items) {
          upsertCase(c);
        }
      })
      .catch(() => {})
      .finally(() => {
        if (!cancelled) {
          setLoadingRemote(false);
          setCheckedRemote(true);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [matched, checkedRemote, upsertCase]);

  if (!matched && loadingRemote) {
    return (
      <Card>
        <CardContent className="space-y-2 p-6">
          <div className="text-[14px] font-medium bs-ink">
            Đang tải chi tiết hồ sơ{" "}
            <code className="font-mono-tech">{params.id}</code>...
          </div>
          <p className="text-[12px] bs-muted">
            Đang đồng bộ dữ liệu từ Backend SecOps.
          </p>
        </CardContent>
      </Card>
    );
  }

  if (!matched) {
    return (
      <Card>
        <CardContent className="space-y-4 p-6">
          <div className="space-y-1">
            <h1 className="text-[18px] font-semibold bs-ink">
              Không tìm thấy hồ sơ
            </h1>
            <p className="text-[13px] bs-muted">
              Không có hồ sơ nào khớp với mã{" "}
              <code className="font-mono-tech bs-ink">{params.id}</code> trong
              hàng đợi SecOps hiện tại.
            </p>
          </div>
          <Button variant="secondary" asChild>
            <Link href="/cases">
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              <span>Quay lại SecOps Triage Workspace</span>
            </Link>
          </Button>
        </CardContent>
      </Card>
    );
  }

  return <CaseDetailContent key={matched.case_id} item={matched} />;
}
