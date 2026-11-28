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
import { getBenchmark } from "@/lib/api";
import { MOCK_BENCHMARK } from "@/lib/mock-data";
import type { BenchmarkReport } from "@/lib/types";

export default function BenchmarkPage() {
  const [report, setReport] = useState<BenchmarkReport>(MOCK_BENCHMARK);

  useEffect(() => {
    getBenchmark()
      .then(setReport)
      .catch(() => {});
  }, []);

  const base = report.metrics_comparison.baseline_lexical;
  const multi = report.metrics_comparison.brandshield_multimodal;

  const chartData = [
    {
      metric: "Precision@K (%)",
      Baseline: Math.round(base.precision_at_k * 1000) / 10,
      BrandShield: Math.round(multi.precision_at_k * 1000) / 10,
    },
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
          {report.is_mock_preview && (
            <Badge variant="abstain">Mock Preview (K3.1 nối số liệu thật)</Badge>
          )}
        </div>
        <h1 className="text-[22px] font-semibold tracking-tight bs-ink">
          Đối sánh Baseline (Tầng 1) vs. BrandShield AI (3 Tầng + Abstain)
        </h1>
        <p className="text-[13px] bs-muted">
          Tập kiểm thử {report.dataset_summary.total_samples} mẫu (
          {report.dataset_summary.impostor_count} Impostor ·{" "}
          {report.dataset_summary.benign_count} Benign/Hard Negative ·{" "}
          {report.dataset_summary.ambiguous_count} Ambiguous) — chiến lược tách{" "}
          <code className="font-mono-tech">{report.dataset_summary.split_strategy}</code>{" "}
          chống data leakage (Cross-Domain Public Split + VN Fintech Hard-Negative Stress-Test).
        </p>
      </section>

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-1">
            <CardTitle className="text-[12px] bs-muted">Precision@K</CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {(multi.precision_at_k * 100).toFixed(1)}%
            </span>
            <span className="font-mono-tech text-[12px] bs-muted">
              Baseline {(base.precision_at_k * 100).toFixed(1)}%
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
            Failure Cases & Phân tích giới hạn ({report.failure_cases.length})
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
              {report.failure_cases.map((fc) => (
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
              ))}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
