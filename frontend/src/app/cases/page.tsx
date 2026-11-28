"use client";

import Link from "next/link";
import { useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  Radio,
  Search,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import { useAppState } from "@/components/providers/app-provider";
import {
  ReviewStatusBadge,
  VerdictBadge,
} from "@/components/shared/verdict-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { scanUrl } from "@/lib/api";
import { SIMULATED_FEED_PRESETS, SOURCE_META } from "@/lib/mock-data";
import type { ReviewStatus, ScanSource, Verdict } from "@/lib/types";
import { formatTimeUtc7, getDisplayUrl, parseUrlParts } from "@/lib/utils";

const ALL_SOURCES: ScanSource[] = [
  "CT_LOGS",
  "CSKH_REPORT",
  "QR_GATEWAY",
  "THREAT_INTEL",
  "QUICK_CHECK",
];

export default function CasesPage() {
  const { cases, upsertCase, setActiveScan } = useAppState();
  const [verdictFilter, setVerdictFilter] = useState<Verdict | "ALL">("ALL");
  const [sourceFilter, setSourceFilter] = useState<ScanSource | "ALL">("ALL");
  const [reviewFilter, setReviewFilter] = useState<ReviewStatus | "ALL">("ALL");
  const [searchQuery, setSearchQuery] = useState("");
  const [simulating, setSimulating] = useState(false);
  const [feedIndex, setFeedIndex] = useState(0);
  const [feedNotice, setFeedNotice] = useState<string | null>(null);

  const summary = {
    total: cases.length,
    impostor: cases.filter((c) => c.decision.verdict === "IMPOSTOR_SUSPECTED")
      .length,
    abstain: cases.filter((c) => c.decision.verdict === "ABSTAIN_NEEDS_REVIEW")
      .length,
    benign: cases.filter((c) => c.decision.verdict === "BENIGN").length,
    pending: cases.filter((c) => c.review.status === "PENDING").length,
  };

  const filteredCases = cases.filter((item) => {
    if (verdictFilter !== "ALL" && item.decision.verdict !== verdictFilter) {
      return false;
    }
    if (sourceFilter !== "ALL" && item.source !== sourceFilter) {
      return false;
    }
    if (reviewFilter !== "ALL" && item.review.status !== reviewFilter) {
      return false;
    }
    if (searchQuery.trim()) {
      const q = searchQuery.trim().toLowerCase();
      return (
        item.case_id.toLowerCase().includes(q) ||
        item.input_url.toLowerCase().includes(q) ||
        getDisplayUrl(item.input_url).toLowerCase().includes(q) ||
        item.signals.layer1_lexical.registered_domain.toLowerCase().includes(q)
      );
    }
    return true;
  });

  const handleSimulateFeed = async () => {
    setSimulating(true);
    setFeedNotice(null);
    try {
      const preset =
        SIMULATED_FEED_PRESETS[feedIndex % SIMULATED_FEED_PRESETS.length];
      const result = await scanUrl(
        { url: preset.url, source: preset.source },
        cases
      );
      const stamped = {
        ...result,
        source: preset.source,
        scanned_at: new Date().toISOString(),
      };
      upsertCase(stamped);
      setActiveScan(stamped);
      setFeedIndex((prev) => prev + 1);
      setFeedNotice(
        `Đã tiếp nhận hồ sơ mới từ ${preset.source}: ${parseUrlParts(preset.url).path}`
      );
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div className="space-y-5 bs-enter">
      <section className="flex flex-col justify-between gap-4 border-b bs-border pb-4 lg:flex-row lg:items-end">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="default">Primary Workspace · MoMo Ecosystem Only</Badge>
            <span className="font-mono-tech text-[12px] bs-muted">
              Upstream Pre-Transaction Brand Protection
            </span>
          </div>
          <h1 className="text-[22px] font-semibold tracking-tight bs-ink">
            SecOps Triage Workspace
          </h1>
          <p className="max-w-3xl text-[13px] leading-relaxed bs-muted">
            Hàng đợi điều phối các URL nghi giả mạo MoMo, Ví Trả Sau (PayLater) và ngân hàng/đối tác
            liên kết thanh toán từ 5 nguồn hợp pháp. Không đọc SMS/Zalo/trình duyệt ngoài; mọi
            quyết định cuối đi qua Human-in-the-Loop kèm Evidence Pack <code className="font-mono-tech">SHA-256</code>.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            type="button"
            variant="default"
            onClick={handleSimulateFeed}
            disabled={simulating}
          >
            <Radio className="h-4 w-4" aria-hidden="true" />
            <span>
              {simulating ? "Đang nạp feed..." : "Simulate CT Logs / CSKH Feed"}
            </span>
          </Button>
          <Button variant="secondary" asChild>
            <Link href="/">
              <span>On-Demand Scan</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </Button>
        </div>
      </section>

      {feedNotice && (
        <div
          role="status"
          className="flex items-center justify-between gap-3 rounded-[6px] border bs-border bs-panel px-4 py-2.5 text-[13px] bs-ink"
        >
          <span>{feedNotice}</span>
          <button
            type="button"
            onClick={() => setFeedNotice(null)}
            className="text-[12px] bs-muted hover:text-[var(--bs-ink)]"
          >
            Đóng
          </button>
        </div>
      )}

      <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-1.5">
            <CardTitle className="flex items-center justify-between text-[12px] font-medium bs-muted">
              <span>Tổng hồ sơ hàng đợi</span>
              <FileCheck2 className="h-4 w-4" aria-hidden="true" />
            </CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {summary.total}
            </span>
            <span className="text-[12px] bs-muted">
              {summary.pending} chờ duyệt
            </span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1.5">
            <CardTitle className="flex items-center justify-between text-[12px] font-medium bs-muted">
              <span>Nghi mạo danh (IMPOSTOR)</span>
              <ShieldAlert
                className="h-4 w-4"
                style={{ color: "var(--bs-imp-dot)" }}
                aria-hidden="true"
              />
            </CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {summary.impostor}
            </span>
            <span className="text-[12px] bs-muted">Ưu tiên xác nhận</span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1.5">
            <CardTitle className="flex items-center justify-between text-[12px] font-medium bs-muted">
              <span>Cổng Abstain (Cần duyệt)</span>
              <AlertTriangle
                className="h-4 w-4"
                style={{ color: "var(--bs-abs-dot)" }}
                aria-hidden="true"
              />
            </CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {summary.abstain}
            </span>
            <span className="text-[12px] bs-muted">Chống chặn nhầm</span>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-1.5">
            <CardTitle className="flex items-center justify-between text-[12px] font-medium bs-muted">
              <span>Chưa phát hiện dấu hiệu giả mạo</span>
              <ShieldCheck
                className="h-4 w-4"
                style={{ color: "var(--bs-ben-dot)" }}
                aria-hidden="true"
              />
            </CardTitle>
          </CardHeader>
          <CardContent className="flex items-baseline justify-between">
            <span className="font-mono-tech text-[24px] font-semibold bs-ink">
              {summary.benign}
            </span>
            <span className="text-[12px] bs-muted">Hard Negatives / Hợp lệ</span>
          </CardContent>
        </Card>
      </section>

      <Card>
        <CardContent className="grid gap-2.5 p-4 text-[12px] sm:grid-cols-4">
          <div className="rounded-[6px] bs-panel p-2.5">
            <div className="font-medium bs-ink">1. Chặn điểm chạm MoMo</div>
            <div className="mt-0.5 bs-muted">
              QR Camera, WebView/Mini App & partner redirect sau khi bấm Confirm.
            </div>
          </div>
          <div className="rounded-[6px] bs-panel p-2.5">
            <div className="font-medium bs-ink">2. Nạp IOC cho Anti-Fraud</div>
            <div className="mt-0.5 bs-muted">
              Đẩy domain, SĐT, TK nhận vào Graph Network chống ATO thượng nguồn.
            </div>
          </div>
          <div className="rounded-[6px] bs-panel p-2.5">
            <div className="font-medium bs-ink">3. Takedown & Safe Browsing</div>
            <div className="mt-0.5 bs-muted">
              Xuất Evidence Pack SHA-256 gửi Registrar, VNCERT & trình duyệt ngoài.
            </div>
          </div>
          <div className="rounded-[6px] bs-panel p-2.5">
            <div className="font-medium bs-ink">4. Truyền thông cảnh báo sớm</div>
            <div className="mt-0.5 bs-muted">
              Chuyển mẫu chiến dịch mới cho Truyền thông & CSKH phát cảnh báo cộng đồng.
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="gap-3 border-b bs-border">
          <div className="flex flex-col justify-between gap-3 lg:flex-row lg:items-center">
            <CardTitle>Hàng đợi hồ sơ SecOps ({filteredCases.length})</CardTitle>
            <div className="relative w-full lg:w-72">
              <Search
                className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 bs-muted"
                aria-hidden="true"
              />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Tìm Case ID, domain, URL..."
                className="h-9 pl-8 text-[12px]"
                aria-label="Tìm kiếm hồ sơ"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[12px]">
            <span className="bs-muted">Kết luận AI:</span>
            {(
              [
                ["ALL", "Tất cả"],
                ["IMPOSTOR_SUSPECTED", "IMPOSTOR"],
                ["ABSTAIN_NEEDS_REVIEW", "ABSTAIN"],
                ["BENIGN", "Chưa thấy giả mạo (BENIGN)"],
              ] as const
            ).map(([val, label]) => (
              <button
                key={val}
                type="button"
                data-active={verdictFilter === val}
                onClick={() => setVerdictFilter(val)}
                className="bs-pill px-2.5 py-1 text-[12px] bs-ink"
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[12px]">
            <span className="bs-muted">Nguồn URL:</span>
            <button
              type="button"
              data-active={sourceFilter === "ALL"}
              onClick={() => setSourceFilter("ALL")}
              className="bs-pill px-2.5 py-1 text-[12px] bs-ink"
            >
              Tất cả nguồn
            </button>
            {ALL_SOURCES.map((src) => (
              <button
                key={src}
                type="button"
                data-active={sourceFilter === src}
                onClick={() => setSourceFilter(src)}
                title={SOURCE_META[src].description}
                className="bs-pill font-mono-tech px-2.5 py-1 text-[11px] bs-ink"
              >
                {src}
              </button>
            ))}

            <span className="ml-auto flex items-center gap-1.5">
              <span className="bs-muted">Duyệt:</span>
              <select
                value={reviewFilter}
                onChange={(e) =>
                  setReviewFilter(e.target.value as ReviewStatus | "ALL")
                }
                aria-label="Lọc theo trạng thái duyệt"
                className="bs-input h-8 px-2 text-[12px]"
              >
                <option value="ALL">Tất cả trạng thái</option>
                <option value="PENDING">Chờ duyệt</option>
                <option value="CONFIRMED_IMPOSTOR">Đã xác nhận giả mạo</option>
                <option value="MARKED_BENIGN">Không phải mạo danh</option>
                <option value="FOLLOW_UP">Theo dõi thêm</option>
              </select>
            </span>
          </div>
        </CardHeader>

        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Hồ sơ / Thời gian (UTC+7)</TableHead>
                <TableHead>URL / Domain</TableHead>
                <TableHead>Nguồn</TableHead>
                <TableHead>Điểm AI</TableHead>
                <TableHead>Kết luận AI</TableHead>
                <TableHead>Phê duyệt</TableHead>
                <TableHead className="text-right">Thao tác</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredCases.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={7} className="py-8 text-center bs-muted">
                    Không có hồ sơ nào khớp bộ lọc hiện tại.
                  </TableCell>
                </TableRow>
              ) : (
                filteredCases.map((item) => {
                  const { host, path } = parseUrlParts(item.input_url);
                  return (
                    <TableRow key={item.case_id}>
                      <TableCell>
                        <div className="font-mono-tech text-[12px] font-medium bs-ink">
                          {item.case_id}
                        </div>
                        <div className="font-mono-tech text-[11px] bs-muted">
                          {formatTimeUtc7(item.scanned_at)}
                        </div>
                      </TableCell>
                      <TableCell className="max-w-[280px]">
                        <div className="truncate text-[13px] font-medium bs-ink">
                          {path}
                        </div>
                        <div className="font-mono-tech truncate text-[11px] bs-muted">
                          {host}
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge
                          variant="muted"
                          className="font-mono-tech text-[11px]"
                          title={SOURCE_META[item.source]?.description}
                        >
                          {item.source}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <span className="font-mono-tech text-[13px] font-semibold bs-ink">
                          {item.decision.risk_score.toFixed(1)}
                        </span>
                        <span className="text-[11px] bs-muted"> / 100</span>
                      </TableCell>
                      <TableCell>
                        <VerdictBadge verdict={item.decision.verdict} mode="short" />
                      </TableCell>
                      <TableCell>
                        <ReviewStatusBadge status={item.review.status} />
                      </TableCell>
                      <TableCell className="text-right">
                        <Button variant="secondary" size="sm" asChild>
                          <Link
                            href={`/cases/${item.case_id}`}
                            onClick={() => setActiveScan(item)}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Chi tiết</span>
                          </Link>
                        </Button>
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
