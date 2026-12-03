import type {
  BenchmarkMetricSet,
  BenchmarkReport,
  BenchmarkSlice,
} from "@/lib/types";

export type BenchmarkSliceKey =
  | "overall"
  | "cross_domain_public_split"
  | "vn_fintech_hard_negative_stress_test";

export interface BenchmarkSliceView {
  key: BenchmarkSliceKey;
  label: string;
  scopeNote: string;
  sampleCount: number;
  impostorCount: number;
  benignCount: number;
  ambiguousCount: number;
  baseline: BenchmarkMetricSet;
  multimodal: BenchmarkMetricSet;
}

export interface BenchmarkChartDatum {
  metric: string;
  Baseline: number | null;
  BrandShield: number | null;
}

type SliceMetricInput = Omit<BenchmarkMetricSet, "name"> & { name?: string };

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isNonNegativeNumber(value: unknown): value is number {
  return isFiniteNumber(value) && value >= 0;
}

function isUsableMetricSet(metrics: unknown): metrics is SliceMetricInput {
  if (!metrics || typeof metrics !== "object") {
    return false;
  }
  const m = metrics as Partial<SliceMetricInput>;
  const validPrecision =
    m.precision_at_k === null || isFiniteNumber(m.precision_at_k);
  const validThreatCoverage =
    m.threat_coverage_recall === undefined ||
    isFiniteNumber(m.threat_coverage_recall);

  return (
    validPrecision &&
    validThreatCoverage &&
    isFiniteNumber(m.recall) &&
    isFiniteNumber(m.false_takedown_risk) &&
    isFiniteNumber(m.abstain_rate) &&
    isFiniteNumber(m.median_latency_ms)
  );
}

function isUsableSlice(slice: unknown): slice is BenchmarkSlice {
  if (!slice || typeof slice !== "object") {
    return false;
  }
  const s = slice as Partial<BenchmarkSlice>;
  const counts = [
    s.sample_count,
    s.impostor_count,
    s.benign_count,
    s.ambiguous_count,
  ];

  return (
    typeof s.label === "string" &&
    s.label.trim().length > 0 &&
    typeof s.scope_note === "string" &&
    counts.every(isNonNegativeNumber) &&
    (s.sample_count ?? 0) > 0 &&
    isUsableMetricSet(s.baseline_lexical) &&
    isUsableMetricSet(s.brandshield_multimodal)
  );
}

function toChartPct(value: number): number {
  return Math.round(value * 1000) / 10;
}

/** Validate top-level benchmark payload and any defined slices. */
export function isUsableReport(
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

  const topLevelValid =
    typeof dataset.split_strategy === "string" &&
    dataset.split_strategy.trim().length > 0 &&
    datasetCounts.every(isNonNegativeNumber) &&
    dataset.total_samples > 0 &&
    typeof baseline?.name === "string" &&
    baseline.name.trim().length > 0 &&
    typeof multimodal?.name === "string" &&
    multimodal.name.trim().length > 0 &&
    isUsableMetricSet(baseline) &&
    isUsableMetricSet(multimodal) &&
    Array.isArray(report.failure_cases);

  if (!topLevelValid) {
    return false;
  }

  if (report.slices !== undefined) {
    if (
      !report.slices ||
      typeof report.slices !== "object" ||
      Array.isArray(report.slices)
    ) {
      return false;
    }

    for (const slice of Object.values(report.slices)) {
      if (slice !== undefined && !isUsableSlice(slice)) {
        return false;
      }
    }
  }

  return true;
}

/** Resolve metadata and baseline/BrandShield metrics for the selected slice, falling back to overall. */
export function getBenchmarkSliceView(
  report: BenchmarkReport,
  sliceKey: BenchmarkSliceKey
): BenchmarkSliceView {
  const overallBaseline = report.metrics_comparison.baseline_lexical;
  const overallMultimodal = report.metrics_comparison.brandshield_multimodal;

  if (sliceKey !== "overall") {
    const slice = report.slices?.[sliceKey];
    if (slice) {
      return {
        key: sliceKey,
        label: slice.label,
        scopeNote: slice.scope_note,
        sampleCount: slice.sample_count,
        impostorCount: slice.impostor_count,
        benignCount: slice.benign_count,
        ambiguousCount: slice.ambiguous_count,
        baseline: {
          ...slice.baseline_lexical,
          name: overallBaseline.name,
        },
        multimodal: {
          ...slice.brandshield_multimodal,
          name: overallMultimodal.name,
        },
      };
    }
  }

  return {
    key: "overall",
    label: "Tổng hợp (Overall)",
    scopeNote: report.dataset_summary.split_strategy,
    sampleCount: report.dataset_summary.total_samples,
    impostorCount: report.dataset_summary.impostor_count,
    benignCount: report.dataset_summary.benign_count,
    ambiguousCount: report.dataset_summary.ambiguous_count,
    baseline: overallBaseline,
    multimodal: overallMultimodal,
  };
}

/** Build BarChart rows, omitting Precision@K when both detectors are null and including Threat Coverage when numeric. */
export function buildBenchmarkChartData(
  baseline: SliceMetricInput,
  multimodal: SliceMetricInput
): BenchmarkChartDatum[] {
  const rows: BenchmarkChartDatum[] = [];

  if (baseline.precision_at_k !== null || multimodal.precision_at_k !== null) {
    rows.push({
      metric: "Precision@K (%)",
      Baseline:
        baseline.precision_at_k === null
          ? null
          : toChartPct(baseline.precision_at_k),
      BrandShield:
        multimodal.precision_at_k === null
          ? null
          : toChartPct(multimodal.precision_at_k),
    });
  }

  if (typeof multimodal.threat_coverage_recall === "number") {
    rows.push({
      metric: "Threat Coverage (%)",
      Baseline: toChartPct(baseline.threat_coverage_recall ?? baseline.recall),
      BrandShield: toChartPct(multimodal.threat_coverage_recall),
    });
  }

  rows.push(
    {
      metric: "Recall (%)",
      Baseline: toChartPct(baseline.recall),
      BrandShield: toChartPct(multimodal.recall),
    },
    {
      metric: "False Takedown Risk (%)",
      Baseline: toChartPct(baseline.false_takedown_risk),
      BrandShield: toChartPct(multimodal.false_takedown_risk),
    },
    {
      metric: "Abstain Rate (%)",
      Baseline: toChartPct(baseline.abstain_rate),
      BrandShield: toChartPct(multimodal.abstain_rate),
    }
  );

  return rows;
}

/** Format a 0..1 metric ratio as a percentage string or N/A when missing. */
export function formatBenchmarkPct(v: number | null | undefined): string {
  return v === null || v === undefined ? "N/A" : `${(v * 100).toFixed(1)}%`;
}
