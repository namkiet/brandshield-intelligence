"use client";

import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { VerdictBadge } from "@/components/shared/verdict-badge";
import { getBenchmark, USE_MOCK } from "@/lib/api";
import { MOCK_BENCHMARK } from "@/lib/mock-data";
import type { BenchmarkReport } from "@/lib/types";

type BenchmarkStatus = "loading" | "error" | "not-ready" | "ready";

function isUsableReport(
  report: BenchmarkReport | null | undefined
): report is BenchmarkReport {
  if (!report || !report.dataset_summary || !report.metrics_comparison) {
    return false;
  }

  const dataset = report.dataset_summary;
  const { baseline_lexical: baseline, brandshield_multimodal: multimodal } =
    report.metrics_comparison;
  const datasetCounts = [
    dataset.total_samples,
    dataset.impostor_count,
    dataset.benign_count,
    dataset.ambiguous_count,
  ];
  const metricValues = [
    baseline?.recall,
    baseline?.false_takedown_risk,
    baseline?.abstain_rate,
    baseline?.median_latency_ms,
    multimodal?.recall,
    multimodal?.false_takedown_risk,
    multimodal?.abstain_rate,
    multimodal?.median_latency_ms,
  ];
  const validPrecision = (v: unknown) =>
    v === null || (typeof v === "number" && Number.isFinite(v));

  return (
    typeof dataset.split_strategy === "string" &&
    dataset.split_strategy.trim().length > 0 &&
    datasetCounts.every(
      (value) => typeof value === "number" && Number.isFinite(value) && value >= 0
    ) &&
    dataset.total_samples > 0 &&
    typeof baseline?.name === "string" &&
    baseline.name.trim().length > 0 &&
    typeof multimodal?.name === "string" &&
    multimodal.name.trim().length > 0 &&
    validPrecision(baseline?.precision_at_k) &&
    validPrecision(multimodal?.precision_at_k) &&
    metricValues.every((value) => typeof value === "number" && Number.isFinite(value)) &&
    Array.isArray(report.failure_cases)
  );
}

export default function BenchmarkPage() {
  const [report, setReport] = useState<BenchmarkReport | null>(
    USE_MOCK ? MOCK_BENCHMARK : null
  );
  const [status, setStatus] = useState<BenchmarkStatus>(
    USE_MOCK ? "ready" : "loading"
  );
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    if (USE_MOCK) return;

    let active = true;
    setStatus("loading");
    getBenchmark()
      .then((result) => {
        if (!active) return;
        if (isUsableReport(result)) {
          setReport(result);
          setStatus("ready");
        } else {
          setReport(null);
          setStatus("not-ready");
        }
      })
      .catch(() => {
        if (!active) return;
        setReport(null);
        setStatus("error");
      });

    return () => {
      active = false;
    };
  }, [retryKey]);

  const readyReport =
    status === "ready" && isUsableReport(report) ? report : null;
  if (!readyReport) {
    return (
      <div className="space-y-5 bs-enter">
        <section className="space-y-1.5 border-b bs-border pb-4">
          <Badge variant="muted">Validation · Benchmark Lab</Badge>
          <h1 className="text-[22px] font-semibold tracking-tight bs-ink">
            Đối sánh Baseline (Tầng 1) vs. BrandShield AI (3 Tầng + Abstain)
          </h1>
        </section>
        <Card>
          <CardContent className="flex flex-col items-start gap-3 py-6">
            <div className="space-y-1">
              <h2 className="text-[15px] font-semibold bs-ink">
                {status === "loading"
                  ? "Đang tải báo cáo benchmark"
                  : status === "error"
                    ? "Không thể tải báo cáo benchmark"
                    : "Benchmark chưa sẵn sàng"}
              </h2>
              <p className="text-[13px] bs-muted" role="status" aria-live="polite">
                {status === "loading"
                  ? "Đang lấy dữ liệu từ API benchmark. Chưa có kết quả đo để hiển thị."
                  : status === "error"
                    ? "API benchmark hoặc artifact chưa khả dụng. Không hiển thị dữ liệu mẫu thay cho kết quả thật."
                    : "API chưa trả về tập kiểm thử và các chỉ số hợp lệ. Chưa có kết quả đo để hiển thị."}
              </p>
            </div>
            {status === "error" && (
              <button
                type="button"
                className="bs-btn-secondary inline-flex h-9 items-center px-3 text-[13px]"
                onClick={() => setRetryKey((key) => key + 1)}
              >
                Thử tải lại
              </button>
            )}
          </CardContent>
        </Card>
      </div>
    );
  }

  const base = readyReport.metrics_comparison.baseline_lexical;
  const multi = readyReport.metrics_comparison.brandshield_multimodal;
  const fmtPct = (v: number | null | undefined) =>
    v === null || v === undefined ? "N/A" : `${(v * 100).toFixed(1)}%`;
  // Precision is N/A (null) when a detector predicts no impostor at all; such a bar is
  // omitted instead of being drawn as a misleading 0%.
  const precisionRows =
    base.precision_at_k === null && multi.precision_at_k === null
      ? []
      : [
          {
            metric: "Precision@K (%)",
            Baseline:
              base.precision_at_k === null ? null : Math.round(base.precision_at_k * 1000) / 10,
            BrandShield:
              multi.precision_at_k === null
                ? null
                : Math.round(multi.precision_at_k * 1000) / 10,
          },
        ];
  const chartData: { metric: string; Baseline: number | null; BrandShield: number | null }[] = [
    ...precisionRows,
    ...(typeof multi.threat_coverage_recall === "number"
      ? [
          {
            metric: "Threat Coverage (%)",
            Baseline: Math.round(base.recall * 1000) / 10,
            BrandShield: Math.round(multi.threat_coverage_recall * 1000) / 10,
          },
        ]
      : []),
    {
      metric: "Recall (%)",
      Baseline: Math.round(base.recall * 1000) / 10,
      BrandShield: Math.round(multi.recall * 1000) / 10,
    },
    {
      metric: "False Takedown Risk (%)",
      Baseline: Math.round(base.false_takedown_risk * 1000) / 10,
      BrandShield: Math.round(multi.false_takedown_risk * 1000) / 10,
    },
    {
      metric: "Abstain Rate (%)",
      Baseline: Math.round(base.abstain_rate * 1000) / 10,
      BrandShield: Math.round(multi.abstain_rate * 1000) / 10,
    },
  ];

  return (
    <div className="space-y-5 bs-enter">
      <section className="space-y-1.5 border-b bs-border pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="muted">Validation · Benchmark Lab</Badge>
          {(USE_MOCK || readyReport.is_mock_preview) && (
            <Badge variant="abstain">Mock Preview · dữ liệu minh họa, không phải kết quả đo</Badge>
          )}
        </div>
        <h1 className="text-[22px] font-semibold tracking-tight bs-ink">
          Đối sánh Baseline (Tầng 1) vs. BrandShield AI (3 Tầng + Abstain)
        </h1>
        <p className="text-[13px] bs-muted">
          Tập kiểm thử {readyReport.dataset_summary.total_samples} mẫu (
          {readyReport.dataset_summary.impostor_count} Impostor ·{" "}
          {readyReport.dataset_summary.benign_count} Benign/Hard Negative ·{" "}
          {readyReport.dataset_summary.ambiguous_count} Ambiguous) — chiến lược tách{" "}
          <code className="font-mono-tech">{readyReport.dataset_summary.split_strategy}</code>.
        </p>
      </section>

      {(USE_MOCK || readyReport.is_mock_preview) && (
        <Card>
          <CardContent className="py-3 text-[13px] bs-muted">
            Bản xem trước minh họa; các chỉ số bên dưới không phải kết quả benchmark đã đo.
          </CardContent>
        </Card>
      )}

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-1">
            <CardTitle className="text-[12px] bs-muted">Precision@K</CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {fmtPct(multi.precision_at_k)}
            </span>
            <span className="font-mono-tech text-[12px] bs-muted">
              Baseline {fmtPct(base.precision_at_k)}
            </span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <CardTitle className="text-[12px] bs-muted">False Takedown Risk</CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {(multi.false_takedown_risk * 100).toFixed(1)}%
            </span>
            <span className="font-mono-tech text-[12px] bs-muted">
              Baseline {(base.false_takedown_risk * 100).toFixed(1)}%
            </span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <CardTitle className="text-[12px] bs-muted">Abstain Rate</CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {(multi.abstain_rate * 100).toFixed(1)}%
            </span>
            <span className="text-[12px] bs-muted">Đẩy chuyên viên duyệt</span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1">
            <CardTitle className="text-[12px] bs-muted">Median Latency</CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {(multi.median_latency_ms / 1000).toFixed(2)}s
            </span>
            <span className="font-mono-tech text-[12px] bs-muted">
              Tầng 1: {base.median_latency_ms}ms
            </span>
          </CardContent>
        </Card>
      </section>

      {readyReport.slices && (
        <section className="grid gap-3 md:grid-cols-2">
          {[
            readyReport.slices.cross_domain_public_split,
            readyReport.slices.vn_fintech_hard_negative_stress_test,
          ]
            .filter((s): s is NonNullable<typeof s> => Boolean(s))
            .map((slice) => (
              <Card key={slice.label}>
                <CardHeader className="pb-2">
                  <CardTitle className="text-[14px]">{slice.label}</CardTitle>
                  <p className="text-[12px] bs-muted">{slice.scope_note}</p>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-2 text-[12px]">
                  <div>
                    <span className="bs-muted">Mẫu:</span>{" "}
                    <span className="font-mono-tech font-medium">
                      {slice.sample_count} ({slice.impostor_count} Imp · {slice.benign_count} Ben ·{" "}
                      {slice.ambiguous_count} Amb)
                    </span>
                  </div>
                  <div>
                    <span className="bs-muted">Precision@K:</span>{" "}
                    <span className="font-mono-tech font-medium">
                      {fmtPct(slice.brandshield_multimodal.precision_at_k)}
                    </span>
                  </div>
                  <div>
                    <span className="bs-muted">Threat Coverage:</span>{" "}
                    <span className="font-mono-tech font-medium">
                      {fmtPct(slice.brandshield_multimodal.threat_coverage_recall)}
                    </span>
                  </div>
                  <div>
                    <span className="bs-muted">False Takedown:</span>{" "}
                    <span className="font-mono-tech font-medium">
                      {fmtPct(slice.brandshield_multimodal.false_takedown_risk)}
                    </span>
                  </div>
                  <div>
                    <span className="bs-muted">Abstain Rate:</span>{" "}
                    <span className="font-mono-tech font-medium">
                      {fmtPct(slice.brandshield_multimodal.abstain_rate)}
                    </span>
                  </div>
                  <div>
                    <span className="bs-muted">Median Latency:</span>{" "}
                    <span className="font-mono-tech font-medium">
                      {(slice.brandshield_multimodal.median_latency_ms / 1000).toFixed(2)}s
                    </span>
                  </div>
                </CardContent>
              </Card>
            ))}
        </section>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Biểu đồ đối sánh chỉ số (%)</CardTitle>
        </CardHeader>
        <CardContent className="h-[300px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={chartData}>
              <CartesianGrid stroke="var(--bs-grid)" strokeDasharray="3 3" />
              <XAxis dataKey="metric" stroke="var(--bs-muted)" fontSize={12} />
              <YAxis stroke="var(--bs-muted)" fontSize={12} unit="%" />
              <Tooltip
                contentStyle={{
                  backgroundColor: "var(--bs-surface)",
                  border: "1px solid var(--bs-border)",
                  color: "var(--bs-ink)",
                  fontSize: "12px",
                }}
              />
              <Legend />
              <Bar
                dataKey="Baseline"
                name={base.name}
                fill="var(--bs-chart-base)"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="BrandShield"
                name={multi.name}
                fill="var(--bs-accent)"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>
            Failure Cases & Phân tích giới hạn ({readyReport.failure_cases.length})
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Kịch bản thực tế</TableHead>
                <TableHead>Nhãn thật / Dự đoán</TableHead>
                <TableHead>Nguyên nhân & Hướng khắc phục</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {readyReport.failure_cases.length ? readyReport.failure_cases.map((fc) => (
                <TableRow key={fc.sample_id}>
                  <TableCell className="font-mono-tech text-[12px] bs-ink">
                    {fc.sample_id}
                  </TableCell>
                  <TableCell className="max-w-[260px] text-[13px] bs-ink">
                    {fc.scenario}
                  </TableCell>
                  <TableCell className="space-y-1">
                    <div className="font-mono-tech text-[11px] bs-muted">
                      True: {fc.true_label}
                    </div>
                    <VerdictBadge verdict={fc.predicted_verdict} mode="short" />
                  </TableCell>
                  <TableCell className="text-[12px] bs-muted">
                    <div>
                      <strong className="bs-ink">Nguyên nhân:</strong> {fc.root_cause}
                    </div>
                    <div className="mt-1">
                      <strong className="bs-ink">Khắc phục:</strong> {fc.mitigation}
                    </div>
                  </TableCell>
                </TableRow>
              )) : (
                <TableRow>
                  <TableCell colSpan={4} className="py-6 text-center text-[13px] bs-muted">
                    Báo cáo không ghi nhận failure case.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
