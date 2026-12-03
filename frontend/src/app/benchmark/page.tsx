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
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { VerdictBadge } from "@/components/shared/verdict-badge";
import { getBenchmark, USE_MOCK } from "@/lib/api";
import {
  buildBenchmarkChartData,
  formatBenchmarkPct,
  getBenchmarkSliceView,
  isUsableReport,
  type BenchmarkSliceKey,
} from "@/lib/benchmark-utils";
import { MOCK_BENCHMARK } from "@/lib/mock-data";
import type { BenchmarkMetricSet, BenchmarkReport } from "@/lib/types";

type BenchmarkStatus = "loading" | "error" | "not-ready" | "ready";

type SliceMetricValues = Omit<BenchmarkMetricSet, "name">;

const SLICE_DEFINITIONS: ReadonlyArray<{
  key: Exclude<BenchmarkSliceKey, "overall">;
  tabLabel: string;
}> = [
  { key: "cross_domain_public_split", tabLabel: "Cross-Domain Public Split" },
  {
    key: "vn_fintech_hard_negative_stress_test",
    tabLabel: "VN Fintech Stress-Test",
  },
];

const SLICE_CARD_METRICS: ReadonlyArray<{
  label: string;
  format: (metrics: SliceMetricValues) => string;
}> = [
  {
    label: "Threat Coverage",
    format: (m) => formatBenchmarkPct(m.threat_coverage_recall ?? m.recall),
  },
  { label: "Precision@K", format: (m) => formatBenchmarkPct(m.precision_at_k) },
  { label: "Recall", format: (m) => formatBenchmarkPct(m.recall) },
  {
    label: "False Takedown",
    format: (m) => formatBenchmarkPct(m.false_takedown_risk),
  },
  { label: "Abstain Rate", format: (m) => formatBenchmarkPct(m.abstain_rate) },
  {
    label: "Median Latency",
    format: (m) =>
      m.median_latency_ms >= 1000
        ? `${(m.median_latency_ms / 1000).toFixed(2)}s`
        : `${m.median_latency_ms}ms`,
  },
];

export default function BenchmarkPage() {
  const [report, setReport] = useState<BenchmarkReport | null>(
    USE_MOCK ? MOCK_BENCHMARK : null
  );
  const [status, setStatus] = useState<BenchmarkStatus>(
    USE_MOCK ? "ready" : "loading"
  );
  const [retryKey, setRetryKey] = useState(0);
  const [activeSlice, setActiveSlice] = useState<BenchmarkSliceKey>("overall");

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

  const sliceView = getBenchmarkSliceView(readyReport, activeSlice);
  const activeKey = sliceView.key;
  const base = sliceView.baseline;
  const multi = sliceView.multimodal;
  const chartData = buildBenchmarkChartData(base, multi);

  const availableSlices = SLICE_DEFINITIONS.flatMap(({ key, tabLabel }) => {
    const slice = readyReport.slices?.[key];
    return slice ? [{ key, tabLabel, slice }] : [];
  });

  const kpiCards = [
    {
      title: "Threat Coverage",
      primary: formatBenchmarkPct(multi.threat_coverage_recall ?? multi.recall),
      secondary: `Baseline ${formatBenchmarkPct(
        base.threat_coverage_recall ?? base.recall
      )}`,
    },
    {
      title: "Precision@K",
      primary: formatBenchmarkPct(multi.precision_at_k),
      secondary: `Baseline ${formatBenchmarkPct(base.precision_at_k)}`,
    },
    {
      title: "False Takedown Risk",
      primary: formatBenchmarkPct(multi.false_takedown_risk),
      secondary: `Baseline ${formatBenchmarkPct(base.false_takedown_risk)}`,
    },
    {
      title: "Abstain Rate",
      primary: formatBenchmarkPct(multi.abstain_rate),
      secondary: "Đẩy chuyên viên duyệt",
    },
    {
      title: "Median Latency",
      primary: `${(multi.median_latency_ms / 1000).toFixed(2)}s`,
      secondary: `Tầng 1: ${base.median_latency_ms}ms`,
    },
  ];

  const showMockBanner = USE_MOCK || readyReport.is_mock_preview;

  return (
    <div className="space-y-5 bs-enter">
      <section className="space-y-1.5 border-b bs-border pb-4">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="muted">Validation · Benchmark Lab</Badge>
          {showMockBanner && (
            <Badge variant="abstain">
              Mock Preview · dữ liệu minh họa, không phải kết quả đo
            </Badge>
          )}
        </div>
        <h1 className="text-[22px] font-semibold tracking-tight bs-ink">
          Đối sánh Baseline (Tầng 1) vs. BrandShield AI (3 Tầng + Abstain)
        </h1>
        <p className="text-[13px] bs-muted">
          {activeKey === "overall" ? (
            <>
              Tập kiểm thử {sliceView.sampleCount} mẫu ({sliceView.impostorCount}{" "}
              Impostor · {sliceView.benignCount} Benign/Hard Negative ·{" "}
              {sliceView.ambiguousCount} Ambiguous)
              {typeof readyReport.dataset_summary.visual_evaluated_samples ===
              "number"
                ? ` · ${readyReport.dataset_summary.visual_evaluated_samples} mẫu đánh giá thị giác`
                : ""}{" "}
              — chiến lược tách{" "}
              <code className="font-mono-tech">{sliceView.scopeNote}</code>.
            </>
          ) : (
            <>
              <strong className="bs-ink">{sliceView.label}</strong>:{" "}
              {sliceView.sampleCount} mẫu ({sliceView.impostorCount} Impostor ·{" "}
              {sliceView.benignCount} Benign/Hard Negative ·{" "}
              {sliceView.ambiguousCount} Ambiguous) — {sliceView.scopeNote}
            </>
          )}
        </p>
      </section>

      {showMockBanner && (
        <Card>
          <CardContent className="py-3 text-[13px] bs-muted">
            Bản xem trước minh họa; các chỉ số bên dưới không phải kết quả
            benchmark đã đo.
          </CardContent>
        </Card>
      )}

      {availableSlices.length > 0 && (
        <Tabs
          value={activeKey}
          onValueChange={(value) => setActiveSlice(value as BenchmarkSliceKey)}
        >
          <TabsList aria-label="Chọn lát cắt benchmark" className="flex-wrap">
            <TabsTrigger value="overall">
              Tổng hợp ({readyReport.dataset_summary.total_samples})
            </TabsTrigger>
            {availableSlices.map(({ key, tabLabel, slice }) => (
              <TabsTrigger key={key} value={key}>
                {tabLabel} ({slice.sample_count})
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      )}

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {kpiCards.map((kpi) => (
          <Card key={kpi.title}>
            <CardHeader className="pb-1">
              <CardTitle className="text-[12px] bs-muted">{kpi.title}</CardTitle>
            </CardHeader>
            <CardContent className="flex items-baseline justify-between gap-2">
              <span className="font-mono-tech text-[24px] font-semibold bs-ink">
                {kpi.primary}
              </span>
              <span className="font-mono-tech text-[12px] bs-muted">
                {kpi.secondary}
              </span>
            </CardContent>
          </Card>
        ))}
      </section>

      <Card>
        <CardContent className="py-3 text-[12px] bs-muted">
          <strong className="bs-ink">Cách đọc chỉ số:</strong> Threat coverage
          tính cả <code className="font-mono-tech">IMPOSTOR_SUSPECTED</code> và{" "}
          <code className="font-mono-tech">ABSTAIN_NEEDS_REVIEW</code>; đây là{" "}
          {readyReport.dataset_summary.total_samples} mẫu offline replay, không
          phải cam kết production. Lưu ý: trường{" "}
          <code className="font-mono-tech">precision_at_k</code> trong JSON là{" "}
          <strong className="bs-ink">Precision tổng (`TP / (TP + FP)`)</strong>{" "}
          trên các ca tự động gắn{" "}
          <code className="font-mono-tech">IMPOSTOR_SUSPECTED</code> (không phải
          xếp hạng top-K), nên hiển thị{" "}
          <code className="font-mono-tech">N/A</code> (và{" "}
          <code className="font-mono-tech">Recall = 0.0%</code>) khi replay
          offline đẩy toàn bộ mối đe dọa sang{" "}
          <code className="font-mono-tech">ABSTAIN_NEEDS_REVIEW</code> để giữ 0%
          khóa nhầm. Tier 3 chỉ gắn cờ{" "}
          <strong className="bs-ink">yêu cầu</strong> sinh trắc học/eKYC như tín
          hiệu social-engineering — hệ thống không xác thực khuôn mặt, không
          phát hiện deepfake/liveness và không truy cập camera.
        </CardContent>
      </Card>

      {availableSlices.length > 0 && (
        <section className="grid gap-3 md:grid-cols-2">
          {availableSlices.map(({ key, slice }) => {
            const isActive = activeKey === key;
            return (
              <Card
                key={key}
                onClick={() => setActiveSlice(key)}
                className={
                  isActive
                    ? "cursor-pointer border-[var(--bs-accent)] ring-1 ring-[var(--bs-accent)] transition-colors"
                    : "cursor-pointer transition-colors hover:border-[var(--bs-border-strong)]"
                }
              >
                <CardHeader className="pb-2">
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="text-[14px]">{slice.label}</CardTitle>
                    <button
                      type="button"
                      aria-pressed={isActive}
                      onClick={(e) => {
                        e.stopPropagation();
                        setActiveSlice(key);
                      }}
                      className={
                        isActive
                          ? "shrink-0 rounded-[4px] bg-[var(--bs-accent-soft)] px-2 py-0.5 text-[11px] font-medium text-[var(--bs-accent)]"
                          : "shrink-0 rounded-[4px] bs-panel px-2 py-0.5 text-[11px] font-medium bs-muted hover:bs-ink"
                      }
                    >
                      {isActive ? "Đang xem" : "Xem lát cắt"}
                    </button>
                  </div>
                  <p className="text-[12px] bs-muted">{slice.scope_note}</p>
                  <p className="font-mono-tech text-[11px] bs-muted">
                    Mẫu: {slice.sample_count} ({slice.impostor_count} Imp ·{" "}
                    {slice.benign_count} Ben · {slice.ambiguous_count} Amb)
                  </p>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-[1fr_auto_auto] gap-x-4 gap-y-1.5 text-[12px]">
                    <span className="font-medium bs-muted">Chỉ số</span>
                    <span className="text-right font-medium bs-muted">
                      Baseline
                    </span>
                    <span className="text-right font-medium bs-ink">
                      BrandShield
                    </span>
                    {SLICE_CARD_METRICS.map((row) => (
                      <div key={row.label} className="contents">
                        <span className="bs-muted">{row.label}</span>
                        <span className="text-right font-mono-tech bs-muted">
                          {row.format(slice.baseline_lexical)}
                        </span>
                        <span className="text-right font-mono-tech font-medium bs-ink">
                          {row.format(slice.brandshield_multimodal)}
                        </span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </section>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Biểu đồ đối sánh chỉ số (%) — {sliceView.label}</CardTitle>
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
            Failure Cases & Phân tích giới hạn (
            {readyReport.failure_cases.length})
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
              {readyReport.failure_cases.length ? (
                readyReport.failure_cases.map((fc) => (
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
                        <strong className="bs-ink">Nguyên nhân:</strong>{" "}
                        {fc.root_cause}
                      </div>
                      <div className="mt-1">
                        <strong className="bs-ink">Khắc phục:</strong>{" "}
                        {fc.mitigation}
                      </div>
                    </TableCell>
                  </TableRow>
                ))
              ) : (
                <TableRow>
                  <TableCell
                    colSpan={4}
                    className="py-6 text-center text-[13px] bs-muted"
                  >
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
