"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  Plus,
  Radio,
  RotateCcw,
  Search,
} from "lucide-react";
import {
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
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
import { getCases, scanUrl, USE_MOCK } from "@/lib/api";
import { SIMULATED_FEED_PRESETS, SOURCE_META } from "@/lib/mock-data";
import type {
  CasesListResponse,
  ReviewStatus,
  ScanResult,
  ScanSource,
  Verdict,
} from "@/lib/types";
import { formatTimeUtc7, getDisplayUrl, parseUrlParts } from "@/lib/utils";

type CasesQuery = {
  verdict: Verdict | "ALL";
  review_status: ReviewStatus | "ALL";
  offset: number;
};

const CASES_PAGE_LIMIT = 50;
const CASES_CACHE_TTL_MS = 60_000;
const casesPageCache = new Map<
  string,
  { response: CasesListResponse; fetchedAt: number; version: number }
>();

function getQueryKey(q: CasesQuery): string {
  return `${q.verdict}|${q.review_status}|${q.offset}`;
}

function patchResponseItems(
  response: CasesListResponse,
  cachedCases: ScanResult[]
): CasesListResponse {
  if (cachedCases.length === 0) return response;
  const byId = new Map(cachedCases.map((item) => [item.case_id, item]));
  let changed = false;
  const items = response.items.map((item) => {
    const fresh = byId.get(item.case_id);
    if (fresh && fresh !== item) {
      changed = true;
      return fresh;
    }
    return item;
  });
  return changed ? { ...response, items } : response;
}

function seedDefaultResponse(
  q: CasesQuery,
  cachedCases: ScanResult[],
  casesTotal: number | null,
  summaryCounts: CasesListResponse["summary_counts"] | null
): CasesListResponse | null {
  if (
    q.verdict !== "ALL" ||
    q.review_status !== "ALL" ||
    q.offset !== 0 ||
    cachedCases.length === 0 ||
    casesTotal === null ||
    summaryCounts === null
  ) {
    return null;
  }
  return {
    total: casesTotal,
    limit: CASES_PAGE_LIMIT,
    offset: 0,
    summary_counts: summaryCounts,
    items: cachedCases.slice(0, CASES_PAGE_LIMIT),
  };
}

const ALL_SOURCES: ScanSource[] = [
  "CT_LOGS",
  "CSKH_REPORT",
  "QR_GATEWAY",
  "THREAT_INTEL",
  "QUICK_CHECK",
];

const SOURCE_COLORS: Record<ScanSource, string> = {
  CT_LOGS: "#0284c7",
  CSKH_REPORT: "#f59e0b",
  QR_GATEWAY: "#7c3aed",
  THREAT_INTEL: "#d81b60",
  QUICK_CHECK: "#10b981",
};

function DonutSummaryCard({
  title,
  total,
  slices,
  activeKey,
  onSelect,
  mounted,
}: {
  title: string;
  total: number;
  slices: Array<{ key: string; label: string; count: number; color: string }>;
  activeKey: string;
  onSelect: (key: string) => void;
  mounted: boolean;
}) {
  const chartData = slices.some((s) => s.count > 0)
    ? slices.filter((s) => s.count > 0)
    : [{ key: "EMPTY", label: "Trống", count: 1, color: "#cbd5e1" }];

  return (
    <Card className="flex flex-col justify-between">
      <CardHeader className="pb-1 pt-3.5">
        <CardTitle className="text-[13px] font-semibold bs-ink">
          {title}
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col justify-between gap-3 pt-1">
        <div className="relative mx-auto h-[136px] w-[136px]">
          <div className="pointer-events-none absolute inset-0 z-0 flex items-center justify-center">
            <span className="font-mono-tech text-[22px] font-semibold bs-ink">
              {total}
            </span>
          </div>
          {mounted && (
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={chartData}
                  dataKey="count"
                  nameKey="label"
                  cx="50%"
                  cy="50%"
                  innerRadius={42}
                  outerRadius={60}
                  paddingAngle={2}
                  strokeWidth={0}
                >
                  {chartData.map((entry) => (
                    <Cell
                      key={entry.key}
                      fill={entry.color}
                      className="cursor-pointer outline-none"
                      onClick={() => {
                        if (entry.key !== "EMPTY") {
                          onSelect(activeKey === entry.key ? "ALL" : entry.key);
                        }
                      }}
                    />
                  ))}
                </Pie>
                <Tooltip
                  wrapperStyle={{ zIndex: 20 }}
                  contentStyle={{
                    fontSize: "11px",
                    padding: "5px 9px",
                    borderRadius: "6px",
                  }}
                  formatter={(value, name) => [
                    `${value ?? 0} hồ sơ`,
                    String(name ?? ""),
                  ]}
                />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-[11px]">
          {slices.map((s) => {
            const selected = activeKey === s.key;
            return (
              <button
                key={s.key}
                type="button"
                onClick={() => onSelect(selected ? "ALL" : s.key)}
                className={`flex items-center gap-1.5 rounded-[4px] px-1.5 py-0.5 text-left transition-colors ${
                  selected ? "bs-panel font-semibold bs-ink" : "bs-muted hover:text-[var(--bs-ink)]"
                }`}
              >
                <span
                  className="h-3 w-1.5 shrink-0 rounded-[1px]"
                  style={{ backgroundColor: s.color }}
                  aria-hidden="true"
                />
                <span className="truncate">{s.label}</span>
                <span className="font-mono-tech ml-auto bs-ink">{s.count}</span>
              </button>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

export default function CasesPage() {
  const {
    cases: cachedCases,
    casesTotal = null,
    summaryCounts: appSummaryCounts = null,
    casesVersion = 0,
    upsertCase,
    setActiveScan,
  } = useAppState();
  const [mounted, setMounted] = useState(false);
  const [query, setQuery] = useState<CasesQuery>({
    verdict: "ALL",
    review_status: "ALL",
    offset: 0,
  });
  const verdictFilter = query.verdict;
  const reviewFilter = query.review_status;
  const setVerdictFilter = (verdict: Verdict | "ALL") =>
    setQuery((prev) => ({ ...prev, verdict, offset: 0 }));
  const setReviewFilter = (review_status: ReviewStatus | "ALL") =>
    setQuery((prev) => ({ ...prev, review_status, offset: 0 }));
  const [sourceFilter, setSourceFilter] = useState<ScanSource | "ALL">("ALL");
  const [pageState, setPageState] = useState<{
    query: CasesQuery;
    response: CasesListResponse | null;
    error: string | null;
    loading: boolean;
  }>(() => {
    if (USE_MOCK) {
      return { query, response: null, error: null, loading: false };
    }
    const cached = casesPageCache.get(getQueryKey(query));
    const initialResponse = cached
      ? patchResponseItems(cached.response, cachedCases)
      : seedDefaultResponse(query, cachedCases, casesTotal, appSummaryCounts);
    return {
      query,
      response: initialResponse,
      error: null,
      loading: !initialResponse,
    };
  });
  const [refreshKey, setRefreshKey] = useState(0);
  const [searchQuery, setSearchQuery] = useState("");
  const [simulating, setSimulating] = useState(false);
  const [feedIndex, setFeedIndex] = useState(0);
  const [feedNotice, setFeedNotice] = useState<string | null>(null);
  const [feedError, setFeedError] = useState<string | null>(null);

  const isInitialMountRef = useRef(true);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    const isInitialMount = isInitialMountRef.current;
    isInitialMountRef.current = false;
    if (USE_MOCK) return;
    const key = getQueryKey(query);
    const cached = casesPageCache.get(key);
    const isFresh =
      isInitialMount &&
      refreshKey === 0 &&
      cached !== undefined &&
      cached.version === casesVersion &&
      Date.now() - cached.fetchedAt < CASES_CACHE_TTL_MS;

    if (isFresh) {
      setPageState({ query, response: cached.response, error: null, loading: false });
      return;
    }

    const fallbackResponse = cached
      ? patchResponseItems(cached.response, cachedCases)
      : seedDefaultResponse(query, cachedCases, casesTotal, appSummaryCounts);
    const backgroundRevalidate =
      isInitialMount && refreshKey === 0 && fallbackResponse !== null;

    const controller = new AbortController();
    setPageState(
      backgroundRevalidate
        ? { query, response: fallbackResponse, error: null, loading: false }
        : { query, response: null, error: null, loading: true }
    );
    getCases({ ...query, limit: CASES_PAGE_LIMIT }, controller.signal)
      .then((response) => {
        if (!controller.signal.aborted) {
          if (query.offset > 0 && response.offset >= response.total) {
            casesPageCache.clear();
            setQuery((prev) => ({
              ...prev,
              offset: Math.max(0, Math.ceil(response.total / response.limit) - 1) * response.limit,
            }));
            return;
          }
          casesPageCache.set(key, {
            response,
            fetchedAt: Date.now(),
            version: casesVersion,
          });
          setPageState({ query, response, error: null, loading: false });
        }
      })
      .catch((err: unknown) => {
        if (!controller.signal.aborted) {
          if (backgroundRevalidate) return;
          setPageState({
            query,
            response: null,
            loading: false,
            error: err instanceof Error ? err.message : "Cannot load cases",
          });
        }
      });
    return () => controller.abort();
  }, [query, refreshKey]);

  const currentPage = pageState.query === query ? pageState.response : null;
  const cases = USE_MOCK ? cachedCases : currentPage?.items ?? [];
  const casesLoading = !USE_MOCK && (pageState.query !== query || pageState.loading);
  const casesError = USE_MOCK || pageState.query !== query ? null : pageState.error;
  const refreshCases = () => setRefreshKey((prev) => prev + 1);
  const selectCase = (item: CasesListResponse["items"][number]) => {
    upsertCase(item);
    setActiveScan(item);
  };
  const summaryCounts = currentPage?.summary_counts;
  const verdictTotal = !USE_MOCK && summaryCounts
    ? Object.values(summaryCounts).reduce((sum, count) => sum + count, 0)
    : cases.length;

  const hasActiveFilter =
    verdictFilter !== "ALL" ||
    sourceFilter !== "ALL" ||
    reviewFilter !== "ALL" ||
    searchQuery.trim() !== "";

  const resetAllFilters = () => {
    setVerdictFilter("ALL");
    setSourceFilter("ALL");
    setReviewFilter("ALL");
    setSearchQuery("");
  };

  const verdictSlices = [
    {
      key: "IMPOSTOR_SUSPECTED",
      label: "Nghi giả mạo",
      count: summaryCounts?.IMPOSTOR_SUSPECTED ?? cases.filter(
        (c) => c.decision.verdict === "IMPOSTOR_SUSPECTED"
      ).length,
      color: "#e11d48",
    },
    {
      key: "ABSTAIN_NEEDS_REVIEW",
      label: "Cần xác minh",
      count: summaryCounts?.ABSTAIN_NEEDS_REVIEW ?? cases.filter(
        (c) => c.decision.verdict === "ABSTAIN_NEEDS_REVIEW"
      ).length,
      color: "#f59e0b",
    },
    {
      key: "BENIGN",
      label: "Chưa thấy giả mạo",
      count: summaryCounts?.BENIGN ?? cases.filter((c) => c.decision.verdict === "BENIGN").length,
      color: "#10b981",
    },
  ];

  const reviewSlices = [
    {
      key: "PENDING",
      label: "Chờ duyệt",
      count: cases.filter((c) => c.review.status === "PENDING").length,
      color: "#0284c7",
    },
    {
      key: "CONFIRMED_IMPOSTOR",
      label: "Đã xác nhận",
      count: cases.filter((c) => c.review.status === "CONFIRMED_IMPOSTOR")
        .length,
      color: "#e11d48",
    },
    {
      key: "MARKED_BENIGN",
      label: "Không mạo danh",
      count: cases.filter((c) => c.review.status === "MARKED_BENIGN").length,
      color: "#10b981",
    },
    {
      key: "FOLLOW_UP",
      label: "Theo dõi thêm",
      count: cases.filter((c) => c.review.status === "FOLLOW_UP").length,
      color: "#f59e0b",
    },
  ];

  const sourceSlices = ALL_SOURCES.map((src) => ({
    key: src,
    label: src
      .replace("_REPORT", "")
      .replace("_GATEWAY", "")
      .replace("THREAT_INTEL", "INTEL")
      .replace("QUICK_CHECK", "QUICK"),
    count: cases.filter((c) => c.source === src).length,
    color: SOURCE_COLORS[src],
  }));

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
        (item.signals.layer1_lexical.registered_domain ?? "").toLowerCase().includes(q)
      );
    }
    return true;
  });

  const handleSimulateFeed = async () => {
    setSimulating(true);
    setFeedNotice(null);
    setFeedError(null);
    try {
      const preset =
        SIMULATED_FEED_PRESETS[feedIndex % SIMULATED_FEED_PRESETS.length];
      const result = await scanUrl(
        { url: preset.url, source: preset.source },
        cases
      );
      upsertCase(result);
      setActiveScan(result);
      if (!USE_MOCK) refreshCases();
      setFeedIndex((prev) => prev + 1);
      setFeedNotice(
        `Đã tiếp nhận hồ sơ mới từ ${preset.source}: ${parseUrlParts(preset.url).path}`
      );
    } catch (err) {
      setFeedError(
        err instanceof Error ? err.message : "Không thể quét mẫu feed"
      );
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div className="space-y-4 bs-enter">
      {/* Overview Header */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-[20px] font-semibold tracking-tight bs-ink">
            SecOps Triage Overview
          </h1>
          <p className="text-[12px] bs-muted">
            Bấm vào biểu đồ hoặc chọn hồ sơ trong hàng đợi để kiểm tra và phê duyệt HITL.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={handleSimulateFeed}
            disabled={simulating}
          >
            <Radio className="h-3.5 w-3.5" aria-hidden="true" />
            <span>
              {simulating ? "Đang nạp feed..." : "Simulate CT Logs / CSKH Feed"}
            </span>
          </Button>
          <Button variant="default" size="sm" asChild>
            <Link href="/">
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Quét URL mới</span>
            </Link>
          </Button>
        </div>
      </div>

      {feedNotice && (
        <div
          role="status"
          className="flex items-center justify-between gap-3 rounded-[6px] border bs-border bs-surface px-4 py-2 text-[12px] bs-ink"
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
      {feedError && (
        <p
          role="alert"
          className="rounded-[6px] border bs-border px-4 py-2 text-[12px]"
          style={{ color: "var(--bs-imp-ink)" }}
        >
          Không thể nạp mẫu feed: {feedError}
        </p>
      )}
      {casesLoading && (
        <p role="status" className="text-[12px] bs-muted">
          Đang tải hàng đợi hồ sơ từ API...
        </p>
      )}
      {casesError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-[6px] border bs-border px-4 py-2 text-[12px]"
          style={{ color: "var(--bs-imp-ink)" }}
        >
          <span>Không thể tải hàng đợi từ API: {casesError}</span>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => void refreshCases()}
            disabled={casesLoading}
          >
            Thử tải lại
          </Button>
        </div>
      )}

      {!USE_MOCK && (
        <p className="text-[12px] bs-muted">
          Kết luận AI: toàn bộ hồ sơ. Trạng thái duyệt và nguồn: chỉ trang API hiện tại.
          Bộ lọc nguồn và tìm kiếm chỉ áp dụng trong trang; kết luận AI và trạng thái duyệt lọc trên API.
        </p>
      )}
      {/* 3 Visual Summary Charts (ServiceNow SIR Overview style) */}
      {(USE_MOCK || currentPage) && (
      <section className="grid gap-4 lg:grid-cols-3" aria-label="Biểu đồ tổng quan SecOps">
        <DonutSummaryCard
          title="Theo kết luận AI (By Verdict)"
          total={verdictTotal}
          slices={verdictSlices}
          activeKey={verdictFilter}
          onSelect={(val) => setVerdictFilter(val as Verdict | "ALL")}
          mounted={mounted}
        />

        <DonutSummaryCard
          title="Theo trạng thái duyệt (By State)"
          total={cases.length}
          slices={reviewSlices}
          activeKey={reviewFilter}
          onSelect={(val) => setReviewFilter(val as ReviewStatus | "ALL")}
          mounted={mounted}
        />

        <DonutSummaryCard
          title="Theo nguồn phát hiện (By Source)"
          total={cases.length}
          slices={sourceSlices}
          activeKey={sourceFilter}
          onSelect={(val) => setSourceFilter(val as ScanSource | "ALL")}
          mounted={mounted}
        />
      </section>
      )}

      {/* ServiceNow-style Dense Queue Table */}
      <Card>
        <CardHeader className="flex flex-col justify-between gap-3 border-b bs-border py-3 lg:flex-row lg:items-center">
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle className="text-[14px]">
              Hàng đợi hồ sơ SecOps
            </CardTitle>
            <Badge variant="muted" className="font-mono-tech text-[11px]">
              {USE_MOCK ? filteredCases.length : `${filteredCases.length} trong trang / ${currentPage?.total ?? "—"} khớp bộ lọc API`}
            </Badge>
            {hasActiveFilter && (
              <button
                type="button"
                onClick={resetAllFilters}
                className="inline-flex items-center gap-1 rounded-[4px] border bs-border px-2 py-0.5 text-[11px] bs-muted hover:text-[var(--bs-ink)]"
              >
                <RotateCcw className="h-3 w-3" aria-hidden="true" />
                <span>Xóa bộ lọc</span>
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="relative w-full sm:w-64">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 bs-muted"
                aria-hidden="true"
              />
              <Input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Tìm Case ID, domain, URL..."
                className="h-8 pl-8 text-[12px]"
                aria-label="Tìm kiếm hồ sơ"
              />
            </div>

            <select
              value={verdictFilter}
              onChange={(e) =>
                setVerdictFilter(e.target.value as Verdict | "ALL")
              }
              aria-label="Lọc theo kết luận AI"
              className="bs-input h-8 px-2 text-[12px]"
            >
              <option value="ALL">Tất cả kết luận</option>
              <option value="IMPOSTOR_SUSPECTED">IMPOSTOR</option>
              <option value="ABSTAIN_NEEDS_REVIEW">ABSTAIN</option>
              <option value="BENIGN">Chưa thấy giả mạo (BENIGN)</option>
            </select>

            <select
              value={sourceFilter}
              onChange={(e) =>
                setSourceFilter(e.target.value as ScanSource | "ALL")
              }
              aria-label="Lọc theo nguồn phát hiện"
              className="bs-input h-8 px-2 text-[12px]"
            >
              <option value="ALL">Tất cả nguồn</option>
              {ALL_SOURCES.map((src) => (
                <option key={src} value={src}>
                  {src}
                </option>
              ))}
            </select>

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
          </div>
        </CardHeader>

        <CardContent className="p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Mã hồ sơ</TableHead>
                <TableHead>Mô tả / URL mục tiêu</TableHead>
                <TableHead>Thời gian (UTC+7)</TableHead>
                <TableHead>Risk Score</TableHead>
                <TableHead>Kết luận AI</TableHead>
                <TableHead>Nguồn</TableHead>
                <TableHead>Trạng thái duyệt</TableHead>
                <TableHead className="text-right">Thao tác</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {filteredCases.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={8} className="py-8 text-center bs-muted">
                    {casesLoading
                      ? "Đang tải hàng đợi hồ sơ..."
                      : casesError
                        ? "Hàng đợi chưa tải được. Hãy thử tải lại."
                        : hasActiveFilter
                          ? "Không có hồ sơ nào khớp bộ lọc hiện tại."
                          : "API chưa có hồ sơ nào trong hàng đợi."}
                  </TableCell>
                </TableRow>
              ) : (
                filteredCases.map((item) => {
                  const { host, path } = parseUrlParts(item.input_url);
                  return (
                    <TableRow key={item.case_id}>
                      <TableCell>
                        <Link
                          href={`/cases/${item.case_id}`}
                          onClick={() => selectCase(item)}
                          className="font-mono-tech text-[12px] font-semibold hover:underline"
                          style={{ color: "var(--bs-accent)" }}
                        >
                          {item.case_id}
                        </Link>
                      </TableCell>
                      <TableCell className="max-w-[260px]">
                        <div className="truncate text-[13px] font-medium bs-ink">
                          {path}
                        </div>
                        <div className="font-mono-tech truncate text-[11px] bs-muted">
                          {host}
                        </div>
                      </TableCell>
                      <TableCell className="font-mono-tech whitespace-nowrap text-[11px] bs-muted">
                        {formatTimeUtc7(item.scanned_at)}
                      </TableCell>
                      <TableCell>
                        <span className="font-mono-tech text-[13px] font-semibold bs-ink">
                          {item.decision.risk_score.toFixed(1)}
                        </span>
                      </TableCell>
                      <TableCell>
                        <VerdictBadge verdict={item.decision.verdict} mode="short" />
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
                        <ReviewStatusBadge status={item.review.status} />
                      </TableCell>
                      <TableCell className="text-right">
                        <Button variant="secondary" size="sm" asChild>
                          <Link
                            href={`/cases/${item.case_id}`}
                            onClick={() => selectCase(item)}
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                            <span>Chi tiết</span>
                            <ArrowRight className="h-3 w-3" aria-hidden="true" />
                          </Link>
                        </Button>
                      </TableCell>
                    </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
          {!USE_MOCK && (
            <nav aria-label="Phân trang hồ sơ" className="flex flex-wrap items-center justify-between gap-3 border-t bs-border p-3 text-[12px]">
              <span role="status">
                {currentPage
                  ? `${currentPage.total === 0 ? 0 : currentPage.offset + 1}–${Math.min(currentPage.offset + currentPage.items.length, currentPage.total)} / ${currentPage.total} hồ sơ khớp bộ lọc API`
                  : casesLoading ? "Đang tải trang..." : "Chưa tải được trang"}
              </span>
              <div className="flex gap-2">
                <Button type="button" variant="outline" size="sm"
                  disabled={casesLoading || !currentPage || currentPage.offset === 0}
                  onClick={() => currentPage && setQuery((prev) => ({ ...prev, offset: Math.max(0, currentPage.offset - currentPage.limit) }))}>
                  Trang trước
                </Button>
                <Button type="button" variant="outline" size="sm"
                  disabled={casesLoading || !currentPage || currentPage.offset + currentPage.limit >= currentPage.total}
                  onClick={() => currentPage && setQuery((prev) => ({ ...prev, offset: currentPage.offset + currentPage.limit }))}>
                  Trang tiếp
                </Button>
              </div>
            </nav>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
