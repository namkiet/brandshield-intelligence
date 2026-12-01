"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  Check,
  ChevronLeft,
  ChevronRight,
  Clock,
  FileDown,
  FileJson,
  ShieldAlert,
  ShieldCheck,
  SkipForward,
  XCircle,
} from "lucide-react";
import {
  AiTierScoresContent,
  EvidenceSummaryInline,
} from "@/components/cases/ai-tier-breakdown";
import { VisualEvidenceViewer } from "@/components/cases/visual-evidence-viewer";
import { useAppState } from "@/components/providers/app-provider";
import {
  ReviewStatusBadge,
  VerdictBadge,
} from "@/components/shared/verdict-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { USE_MOCK, findCaseById, reviewCase } from "@/lib/api";
import {
  downloadEvidenceJson,
  downloadEvidencePdf,
} from "@/lib/evidence-pack";
import type { ReviewStatus, ScanResult } from "@/lib/types";
import { formatTimeUtc7, getDisplayUrl, parseUrlParts } from "@/lib/utils";

function CaseDetailContent({
  item,
  allCases,
}: {
  item: ScanResult;
  allCases: ScanResult[];
}) {
  const router = useRouter();
  const { updateCaseReview } = useAppState();
  const [note, setNote] = useState(item.review.analyst_note ?? "");
  const [reviewedBy, setReviewedBy] = useState(
    item.review.reviewed_by ?? "secops-demo@brandshield.local"
  );
  const [saving, setSaving] = useState(false);
  const [savedFeedback, setSavedFeedback] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [exportingPdf, setExportingPdf] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const currentIndex = allCases.findIndex((c) => c.case_id === item.case_id);
  const prevCase = currentIndex > 0 ? allCases[currentIndex - 1] : null;
  const nextCase =
    currentIndex >= 0 && currentIndex < allCases.length - 1
      ? allCases[currentIndex + 1]
      : null;
  const nextPendingCase =
    allCases.find(
      (c) => c.case_id !== item.case_id && c.review.status === "PENDING"
    ) ?? null;

  const handleDecision = async (status: ReviewStatus) => {
    setSaving(true);
    setSavedFeedback(null);
    setSaveError(null);
    const analystId = reviewedBy.trim() || "secops-demo@brandshield.local";
    const defaultNote =
      note.trim() ||
      (status === "CONFIRMED_IMPOSTOR"
        ? "Xác nhận giả mạo thương hiệu."
        : status === "MARKED_BENIGN"
          ? "Không phải mạo danh — chưa phát hiện dấu hiệu giả mạo thương hiệu."
          : "Đưa vào danh sách theo dõi thêm.");
    try {
      const res = await reviewCase(item.case_id, {
        status,
        analyst_note: defaultNote,
        reviewed_by: analystId,
      });
      updateCaseReview(item.case_id, res.review);
      setNote(res.review.analyst_note);
      setReviewedBy(res.review.reviewed_by ?? analystId);
      setSavedFeedback(
        status === "CONFIRMED_IMPOSTOR"
          ? "Đã xác nhận giả mạo."
          : status === "MARKED_BENIGN"
            ? "Đã đánh dấu 'Không phải mạo danh'."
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

  const verdictBadgeVariant =
    item.decision.verdict === "IMPOSTOR_SUSPECTED"
      ? "impostor"
      : item.decision.verdict === "ABSTAIN_NEEDS_REVIEW"
        ? "abstain"
        : "benign";

  return (
    <div className="space-y-3 bs-enter">
      {/* Top Workspace Bar: Back + Queue Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b bs-border pb-2.5">
        <Link
          href="/cases"
          className="inline-flex items-center gap-1.5 rounded-[6px] border bs-border bs-panel px-2.5 py-1.5 text-[12px] bs-muted hover:text-[var(--bs-ink)]"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Quay lại SecOps Triage Workspace</span>
        </Link>

        <div className="flex flex-wrap items-center gap-1.5">
          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={!prevCase}
            onClick={() => prevCase && router.push(`/cases/${prevCase.case_id}`)}
            title="Hồ sơ trước"
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Trước</span>
          </Button>

          <select
            aria-label="Chọn hồ sơ trong hàng đợi"
            value={item.case_id}
            onChange={(e) => router.push(`/cases/${e.target.value}`)}
            className="font-mono-tech h-8 max-w-[260px] rounded-[6px] border bs-border bs-surface px-2.5 text-[12px] bs-ink focus:outline-none"
          >
            {allCases.map((c, idx) => (
              <option key={c.case_id} value={c.case_id}>
                {idx + 1}/{allCases.length} đã tải · {c.case_id} (
                {parseUrlParts(c.input_url).host})
              </option>
            ))}
          </select>

          <Button
            type="button"
            variant="outline"
            size="sm"
            disabled={!nextCase}
            onClick={() => nextCase && router.push(`/cases/${nextCase.case_id}`)}
            title="Hồ sơ tiếp"
          >
            <span>Tiếp</span>
            <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>

          {nextPendingCase && (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              onClick={() => router.push(`/cases/${nextPendingCase.case_id}`)}
              title="Chuyển nhanh tới hồ sơ đang chờ duyệt tiếp theo"
            >
              <SkipForward className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Ca chờ duyệt tiếp</span>
            </Button>
          )}
        </div>
      </div>

      {/* Compact Case Identity Strip */}
      <div className="flex shrink-0 flex-col justify-between gap-2 rounded-[6px] border bs-border bs-surface px-4 py-2.5 lg:flex-row lg:items-center">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="font-mono-tech text-[18px] font-semibold bs-ink">
              {item.case_id}
            </h1>
            <VerdictBadge verdict={item.decision.verdict} mode="secops" />
            <ReviewStatusBadge status={item.review.status} />
            <Badge variant="muted" className="font-mono-tech text-[11px]">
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
      </div>

      {/* Alerts */}
      {item.evidence_summary.prompt_injection_detected && (
        <div className="flex items-center gap-2 rounded-[6px] border bs-badge-imp px-4 py-2 text-[13px]">
          <ShieldAlert className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Phát hiện nỗ lực <strong>Prompt Injection</strong> trong DOM ẩn nhưng đã bị vô hiệu hóa — LLM bị khóa quyền ghi đè{" "}
            <code className="font-mono-tech">verdict</code>.
          </span>
        </div>
      )}

      {item.decision.verdict === "BENIGN" && (
        <div className="flex items-center gap-2 rounded-[6px] border bs-badge-ben px-4 py-2 text-[12px]">
          <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            <strong>Chưa phát hiện dấu hiệu giả mạo thương hiệu</strong> (No Brand Impersonation Signal) — kết luận này không đồng nghĩa bảo chứng an toàn tuyệt đối.
          </span>
        </div>
      )}

      {/* 2-Column SecOps Investigation Workbench */}
      <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_360px] xl:grid-cols-[minmax(0,1fr)_380px]">
        {/* Left Column: Visual Evidence + 3-Tier AI + Domain/TLS */}
        <div className="min-w-0">
          <VisualEvidenceViewer
            item={item}
            middleSlot={<AiTierScoresContent item={item} />}
          />
        </div>

        {/* Right Column: Compact Unified AI Summary + SHA-256 + Sticky HITL Rail */}
        <aside className="min-w-0 lg:sticky lg:top-4">
          <Card>
            <CardHeader className="border-b bs-border px-4 py-3">
              <div className="flex items-center justify-between gap-2">
                <CardTitle className="text-[14px]">
                  Tóm tắt AI &amp; Phê duyệt HITL
                </CardTitle>
                <Badge
                  variant={verdictBadgeVariant}
                  className="font-mono-tech px-2 py-0.5 text-[12px] font-semibold"
                >
                  Risk {item.decision.risk_score.toFixed(1)} / 100
                </Badge>
              </div>
              {item.review.reviewed_at ? (
                <p className="font-mono-tech text-[12px] bs-muted">
                  Duyệt bởi {item.review.reviewed_by ?? "secops-demo"} ·{" "}
                  {formatTimeUtc7(item.review.reviewed_at)}
                </p>
              ) : (
                <p className="text-[12px] bs-muted">
                  Chưa có quyết định cuối — chờ chuyên viên xác nhận.
                </p>
              )}
            </CardHeader>

            <CardContent className="space-y-3 p-4">
              <EvidenceSummaryInline item={item} />

              <div className="space-y-2.5 border-t bs-border pt-3">
                {item.decision.abstain_reason && (
                  <div className="rounded-[6px] border bs-badge-abs px-2.5 py-1.5 text-[12px]">
                    <strong>Abstain:</strong> {item.decision.abstain_reason}
                  </div>
                )}

                <Textarea
                  id="analyst-note"
                  rows={2}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  placeholder="Ghi chú thẩm định của chuyên viên..."
                  aria-label="Ghi chú thẩm định SecOps"
                  className="min-h-[58px] text-[13px]"
                />

                <div className="flex items-center gap-2">
                  <label
                    htmlFor="reviewed-by"
                    className="shrink-0 text-[12px] font-medium bs-muted"
                  >
                    Duyệt bởi
                  </label>
                  <Input
                    id="reviewed-by"
                    type="text"
                    value={reviewedBy}
                    onChange={(e) => setReviewedBy(e.target.value)}
                    placeholder="secops-demo@brandshield.local"
                    aria-label="Chuyên viên phê duyệt"
                    className="font-mono-tech h-8 text-[12px]"
                  />
                </div>

                <div className="grid gap-1.5">
                  <Button
                    type="button"
                    variant="default"
                    size="sm"
                    disabled={saving}
                    aria-pressed={item.review.status === "CONFIRMED_IMPOSTOR"}
                    className={`w-full justify-start text-[12px] ${
                      item.review.status === "CONFIRMED_IMPOSTOR"
                        ? "ring-2 ring-[var(--bs-imp-dot)] ring-offset-2 ring-offset-[var(--bs-surface)]"
                        : ""
                    }`}
                    onClick={() => handleDecision("CONFIRMED_IMPOSTOR")}
                  >
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                    <span>Xác nhận giả mạo</span>
                  </Button>

                  <div className="grid grid-cols-2 gap-1.5">
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      disabled={saving}
                      aria-pressed={item.review.status === "MARKED_BENIGN"}
                      className={`justify-start px-2.5 text-[12px] ${
                        item.review.status === "MARKED_BENIGN"
                          ? "ring-2 ring-[var(--bs-ben-dot)] ring-offset-2 ring-offset-[var(--bs-surface)]"
                          : ""
                      }`}
                      onClick={() => handleDecision("MARKED_BENIGN")}
                    >
                      <XCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      <span>Không phải mạo danh</span>
                    </Button>

                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      disabled={saving}
                      aria-pressed={item.review.status === "FOLLOW_UP"}
                      className={`justify-start px-2.5 text-[12px] ${
                        item.review.status === "FOLLOW_UP"
                          ? "ring-2 ring-[var(--bs-abs-dot)] ring-offset-2 ring-offset-[var(--bs-surface)]"
                          : ""
                      }`}
                      onClick={() => handleDecision("FOLLOW_UP")}
                    >
                      <Clock className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      <span>Theo dõi thêm</span>
                    </Button>
                  </div>
                </div>

                {savedFeedback && (
                  <div
                    role="status"
                    className="flex flex-wrap items-center justify-between gap-2 rounded-[6px] border bs-border bs-panel px-2.5 py-1.5 text-[12px] bs-ink"
                  >
                    <span className="font-medium">{savedFeedback}</span>
                    {nextPendingCase && (
                      <button
                        type="button"
                        onClick={() => router.push(`/cases/${nextPendingCase.case_id}`)}
                        className="inline-flex items-center gap-0.5 font-medium underline hover:opacity-80"
                      >
                        <span>Ca tiếp</span>
                        <ChevronRight className="h-3 w-3" aria-hidden="true" />
                      </button>
                    )}
                  </div>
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

              {/* Evidence Pack Export Row */}
              <div className="space-y-1.5 border-t bs-border pt-2.5">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex min-w-0 items-center gap-1.5 whitespace-nowrap">
                    <span className="text-[12px] font-semibold bs-ink">
                      Evidence Pack
                    </span>
                    <Badge
                      variant={
                        item.review.status === "CONFIRMED_IMPOSTOR"
                          ? "impostor"
                          : "muted"
                      }
                      className="font-mono-tech shrink-0 px-1.5 py-0 text-[10px]"
                    >
                      {item.review.status === "CONFIRMED_IMPOSTOR"
                        ? "Sẵn sàng"
                        : "Nội bộ"}
                    </Badge>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Button
                      type="button"
                      variant="secondary"
                      size="sm"
                      disabled={exportingPdf}
                      onClick={async () => {
                        setExportingPdf(true);
                        setExportError(null);
                        try {
                          await downloadEvidencePdf(item);
                        } catch (err) {
                          setExportError(
                            err instanceof Error
                              ? err.message
                              : "Không thể xuất file PDF."
                          );
                        } finally {
                          setExportingPdf(false);
                        }
                      }}
                      aria-label="Tải Evidence Pack (.PDF)"
                      title="Tải biên bản Evidence Pack (.PDF)"
                      className="h-7 px-2 text-[12px]"
                    >
                      <FileDown className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      <span>{exportingPdf ? "Đang tạo..." : ".PDF"}</span>
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => downloadEvidenceJson(item)}
                      aria-label="Tải Evidence Pack (.JSON)"
                      title="Tải gói dữ liệu Evidence Pack (.JSON)"
                      className="h-7 px-2 text-[12px]"
                    >
                      <FileJson className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                      <span>.JSON</span>
                    </Button>
                  </div>
                </div>
                {exportError && (
                  <p
                    role="alert"
                    className="text-[11px]"
                    style={{ color: "var(--bs-imp-ink)" }}
                  >
                    {exportError}
                  </p>
                )}
              </div>
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  );
}

export default function CaseDetailPage() {
  const params = useParams<{ id: string }>();
  const { cases, upsertCase } = useAppState();
  const matched = cases.find((c) => c.case_id === params.id);
  const upsertRef = useRef(upsertCase);
  upsertRef.current = upsertCase;
  const [remote, setRemote] = useState<{
    id: string;
    loading: boolean;
    error: string | null;
  } | null>(null);
  const [retryKey, setRetryKey] = useState(0);
  const hasMatch = Boolean(matched);
  const loadingRemote = !USE_MOCK && !matched &&
    (remote?.id !== params.id || remote.loading);
  const remoteError = remote?.id === params.id ? remote.error : null;

  useEffect(() => {
    if (hasMatch || USE_MOCK) return;
    const id = params.id;
    const controller = new AbortController();
    setRemote({ id, loading: true, error: null });
    findCaseById(id, controller.signal)
      .then((item) => {
        if (controller.signal.aborted) return;
        if (item) upsertRef.current(item);
        setRemote({ id, loading: false, error: null });
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          setRemote({
            id, loading: false,
            error: err instanceof Error ? err.message : "Cannot load case",
          });
        }
      });
    return () => controller.abort();
  }, [params.id, hasMatch, retryKey]);

  if (!matched && remoteError) {
    return (
      <Card>
        <CardContent className="space-y-4 p-6">
          <p role="alert">Không thể tải hồ sơ: {remoteError}</p>
          <Button type="button" variant="secondary" onClick={() => setRetryKey((prev) => prev + 1)}>
            Thử tải lại
          </Button>
          <Button variant="outline" asChild><Link href="/cases">Quay lại hàng đợi</Link></Button>
        </CardContent>
      </Card>
    );
  }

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

  return (
    <CaseDetailContent
      key={matched.case_id}
      item={matched}
      allCases={cases}
    />
  );
}
