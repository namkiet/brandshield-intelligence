"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  Loader2,
  Lock,
  Search,
  ShieldCheck,
} from "lucide-react";
import { useAppState } from "@/components/providers/app-provider";
import { VerdictBadge } from "@/components/shared/verdict-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { scanUrl } from "@/lib/api";
import {
  QUICK_SAMPLE_PILLS,
  getConsumerGuidance,
} from "@/lib/mock-data";
import type { ScanSource } from "@/lib/types";
import { getDisplayUrl } from "@/lib/utils";

const SCAN_PROGRESS_STEPS = [
  { label: "Sandbox", detail: "Cô lập & chụp giao diện" },
  { label: "Tier 1/2/3", detail: "Lexical · SigLIP 2 · DOM" },
  { label: "Abstain Gate", detail: "Kiểm soát độ tin cậy" },
  { label: "Evidence Summary", detail: "Tóm tắt dẫn chứng & SHA-256" },
] as const;

export default function OnDemandScanPage() {
  const { cases, activeScan, setActiveScan, upsertCase } = useAppState();
  const [urlInput, setUrlInput] = useState(activeScan?.input_url ?? "");
  const [source, setSource] = useState<ScanSource>("QUICK_CHECK");
  const [scanning, setScanning] = useState(false);
  const [scanStep, setScanStep] = useState(0);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!scanning) {
      setScanStep(0);
      return;
    }
    setScanStep(0);
    const timers = [
      setTimeout(() => setScanStep(1), 1200),
      setTimeout(() => setScanStep(2), 3200),
      setTimeout(() => setScanStep(3), 5500),
    ];
    return () => timers.forEach(clearTimeout);
  }, [scanning]);

  const runScan = async (targetUrl: string, scanSource: ScanSource = source) => {
    const trimmed = targetUrl.trim();
    if (!trimmed.startsWith("http://") && !trimmed.startsWith("https://")) {
      setErrorMsg("URL phải bắt đầu bằng http:// hoặc https://");
      return;
    }
    setErrorMsg(null);
    setScanning(true);
    try {
      const result = await scanUrl(
        { url: trimmed, source: scanSource },
        cases
      );
      setActiveScan(result);
      upsertCase(result);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Không thể quét URL");
    } finally {
      setScanning(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runScan(urlInput, source);
  };

  const guidance = activeScan ? getConsumerGuidance(activeScan) : null;

  return (
    <div className="space-y-5 bs-enter">
      <section className="flex flex-col justify-between gap-4 border-b bs-border pb-4 lg:flex-row lg:items-end">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="muted">Secondary Tool · On-Demand Scan / Report</Badge>
            <span className="font-mono-tech text-[12px] bs-muted">
              MoMo Ecosystem Only · 1-Click Demo cho BGK
            </span>
          </div>
          <h1 className="text-[22px] font-semibold tracking-tight bs-ink">
            Kiểm tra nhanh & Báo cáo URL nghi ngờ
          </h1>
          <p className="max-w-3xl text-[13px] leading-relaxed bs-muted">
            Công cụ tra cứu đơn lẻ dành cho chuyên viên SecOps/CSKH tiếp nhận link báo cáo (và
            cổng kiểm thử 8 kịch bản mẫu 1-Click cho Ban Giám Khảo). Luồng vận hành chính chạy tự
            động tại{" "}
            <Link href="/cases" className="underline bs-ink">
              SecOps Triage Workspace
            </Link>
            .
          </p>
        </div>

        <Button variant="default" asChild>
          <Link href="/cases">
            <span>Mở SecOps Triage Workspace</span>
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Button>
      </section>

      <Card>
        <CardHeader className="pb-3">
          <CardTitle>Quét URL qua Safe Sandbox & AI 3 tầng</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <form onSubmit={handleSubmit} className="flex flex-col gap-2.5 sm:flex-row">
            <Input
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="https://..."
              aria-label="URL cần kiểm tra"
              className="font-mono-tech flex-1"
            />
            <select
              value={source}
              onChange={(e) => setSource(e.target.value as ScanSource)}
              aria-label="Nguồn tiếp nhận"
              className="bs-input h-11 px-3 text-[13px]"
            >
              <option value="QUICK_CHECK">QUICK_CHECK (Tra cứu / BGK)</option>
              <option value="CSKH_REPORT">CSKH_REPORT (Báo cáo CSKH)</option>
              <option value="QR_GATEWAY">QR_GATEWAY (QR Camera)</option>
              <option value="CT_LOGS">CT_LOGS (SSL Watchlist)</option>
              <option value="THREAT_INTEL">THREAT_INTEL (Tình báo mối đe dọa)</option>
            </select>
            <Button type="submit" disabled={scanning}>
              <Search className="h-4 w-4" aria-hidden="true" />
              <span>{scanning ? "Đang quét..." : "Quét ngay"}</span>
            </Button>
          </form>

          {errorMsg && (
            <p role="alert" className="text-[12px]" style={{ color: "var(--bs-imp-ink)" }}>
              {errorMsg}
            </p>
          )}

          <div className="space-y-2">
            <div className="text-[12px] font-medium bs-muted">
              8 Kịch bản mẫu 1-Click (Hệ sinh thái MoMo · Hợp pháp 100%):
            </div>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
              {QUICK_SAMPLE_PILLS.map((pill) => {
                const isSelected = activeScan?.input_url === pill.url;
                return (
                  <button
                    key={pill.id}
                    type="button"
                    data-active={isSelected}
                    disabled={scanning}
                    onClick={() => {
                      setUrlInput(pill.url);
                      const intendedSource = source;
                      void runScan(pill.url, intendedSource);
                    }}
                    className="bs-pill flex flex-col items-start gap-1 p-2.5 text-left"
                  >
                    <span className="text-[12px] font-medium bs-ink">
                      {pill.label}
                    </span>
                    <span className="text-[11px] bs-muted">{pill.user_tag}</span>
                  </button>
                );
              })}
            </div>
          </div>
        </CardContent>
      </Card>

      {scanning ? (
        <Card role="status" aria-live="polite" aria-label="Tiến trình quét URL 4 bước">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center gap-2 text-[14px]">
              <Loader2 className="h-4 w-4 animate-spin" style={{ color: "var(--bs-accent)" }} aria-hidden="true" />
              <span>Đang quét URL qua pipeline 4 bước (tối đa 45s, tự thử lại nếu HF Space khởi động)...</span>
            </CardTitle>
          </CardHeader>
          <CardContent className="pt-0">
            <ol className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {SCAN_PROGRESS_STEPS.map((step, idx) => {
                const isDone = idx < scanStep;
                const isActive = idx === scanStep;
                return (
                  <li
                    key={step.label}
                    data-step-state={isDone ? "done" : isActive ? "active" : "pending"}
                    className={`rounded-[6px] border p-3 transition-colors ${
                      isActive
                        ? "bs-surface"
                        : isDone
                        ? "bs-panel"
                        : "bs-panel opacity-65"
                    }`}
                    style={
                      isActive
                        ? { borderColor: "var(--bs-accent)" }
                        : isDone
                        ? { borderColor: "var(--bs-ben-bd)" }
                        : undefined
                    }
                  >
                    <div className="flex items-center gap-2 text-[12px] font-semibold bs-ink">
                      {isDone ? (
                        <CheckCircle2
                          className="h-4 w-4 shrink-0"
                          style={{ color: "var(--bs-ben-ink)" }}
                          aria-hidden="true"
                        />
                      ) : isActive ? (
                        <Loader2
                          className="h-4 w-4 shrink-0 animate-spin"
                          style={{ color: "var(--bs-accent)" }}
                          aria-hidden="true"
                        />
                      ) : (
                        <span className="font-mono-tech inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full border bs-border text-[10px] bs-muted">
                          {idx + 1}
                        </span>
                      )}
                      <span>
                        {idx + 1}. {step.label}
                      </span>
                    </div>
                    <p className="mt-1 pl-6 text-[11px] bs-muted">{step.detail}</p>
                  </li>
                );
              })}
            </ol>
          </CardContent>
        </Card>
      ) : activeScan && guidance ? (
      <Card>
        <CardHeader className="flex flex-col justify-between gap-2 border-b bs-border sm:flex-row sm:items-center">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <VerdictBadge verdict={activeScan.decision.verdict} mode="consumer" />
              <Badge variant="muted" className="font-mono-tech text-[11px]">
                {activeScan.source}
              </Badge>
              <span className="font-mono-tech text-[12px] bs-muted">
                Risk {activeScan.decision.risk_score.toFixed(1)} / 100
              </span>
            </div>
            <p className="font-mono-tech break-all text-[12px] bs-muted">
              <span className="font-semibold bs-ink">{getDisplayUrl(activeScan.input_url)}</span>
              {getDisplayUrl(activeScan.input_url) !== activeScan.input_url && (
                <span className="ml-2 text-[11px] text-emerald-600">
                  (Live Test: {activeScan.input_url})
                </span>
              )}
            </p>
          </div>

          <Button variant="secondary" size="sm" asChild>
            <Link href={`/cases/${activeScan.case_id}`}>
              <span>Mở SecOps Case Detail</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </Button>
        </CardHeader>

        <CardContent className="space-y-3 pt-4 text-[13px]">
          <div className={`rounded-[6px] border p-3 ${guidance.toneClass}`}>
            <div className="font-medium">{guidance.actionTitle}</div>
            <p className="mt-1 text-[12px] opacity-90">{guidance.actionText}</p>
            <p className="mt-1 text-[11px] opacity-80">{guidance.domainNote}</p>
          </div>

          <div className="rounded-[6px] bs-panel p-3">
            <div className="flex items-center gap-1.5 font-medium bs-ink">
              <ShieldCheck className="h-4 w-4" aria-hidden="true" />
              <span>Tóm tắt bằng chứng AI (Grounded)</span>
            </div>
            <p className="mt-1 bs-muted">{activeScan.evidence_summary.summary_vi}</p>
            <ul className="mt-2 list-disc space-y-1 pl-4 text-[12px] bs-muted">
              {activeScan.evidence_summary.evidence_bullets.map((b, i) => (
                <li key={i}>{b}</li>
              ))}
            </ul>
          </div>

          <div className="flex items-center gap-2 text-[11px] bs-muted">
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            <span>SHA-256:</span>
            <code className="font-mono-tech truncate bs-ink">
              {activeScan.evidence_summary.sha256_hash}
            </code>
          </div>
        </CardContent>
      </Card>
      ) : (
        <Card>
          <CardContent className="p-6 text-[13px] bs-muted">
            Chưa có kết quả quét. Nhập URL hoặc chọn một kịch bản mẫu để bắt đầu.
          </CardContent>
        </Card>
      )}
    </div>
  );
}
