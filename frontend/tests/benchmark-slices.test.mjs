import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import test from "node:test";
import ts from "typescript";

const frontendDir = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(frontendDir, "..");

function loadTs(rel, dependencies = {}, globals = {}) {
  const source = fs.readFileSync(path.join(frontendDir, rel), "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      jsx: ts.JsxEmit.ReactJSX,
      target: ts.ScriptTarget.ES2022,
    },
  }).outputText;
  const module = { exports: {} };
  const placeholders = new Proxy(
    { __esModule: true, default: "Component" },
    { get: (target, key) => target[key] ?? String(key) }
  );
  vm.runInNewContext(compiled, {
    module,
    exports: module.exports,
    require: (name) => dependencies[name] ?? placeholders,
    process: { env: { NEXT_PUBLIC_USE_MOCK: "false" } },
    ...globals,
  });
  return module.exports;
}

const utils = loadTs("src/lib/benchmark-utils.ts");
const realBenchmark = JSON.parse(
  fs.readFileSync(path.join(repoRoot, "benchmark", "benchmark_results.json"), "utf8")
);

function cloneReal() {
  return JSON.parse(JSON.stringify(realBenchmark));
}

function plain(value) {
  return JSON.parse(JSON.stringify(value));
}

function collectNodes(node) {
  if (!node || typeof node !== "object") return [];
  if (Array.isArray(node)) return node.flatMap(collectNodes);
  return [node, ...collectNodes(node.props?.children)];
}

function collectText(node) {
  if (node == null || typeof node === "boolean") return "";
  if (typeof node !== "object") return String(node);
  if (Array.isArray(node)) return node.map(collectText).join("");
  return collectText(node.props?.children);
}

test("isUsableReport() accepts real 131-sample 2-slice report and rejects malformed reports/slices", () => {
  assert.equal(realBenchmark.is_mock_preview, false);
  assert.equal(realBenchmark.dataset_summary.total_samples, 131);
  assert.equal(
    realBenchmark.slices.vn_fintech_hard_negative_stress_test.brandshield_multimodal
      .precision_at_k,
    null
  );
  assert.equal(utils.isUsableReport(realBenchmark), true);

  assert.equal(utils.isUsableReport(null), false);
  assert.equal(utils.isUsableReport(undefined), false);

  const zeroTotal = cloneReal();
  zeroTotal.dataset_summary.total_samples = 0;
  assert.equal(utils.isUsableReport(zeroTotal), false);

  const badSlicesType = cloneReal();
  badSlicesType.slices = null;
  assert.equal(utils.isUsableReport(badSlicesType), false);

  const emptySliceLabel = cloneReal();
  emptySliceLabel.slices.cross_domain_public_split.label = "   ";
  assert.equal(utils.isUsableReport(emptySliceLabel), false);

  const zeroSliceCount = cloneReal();
  zeroSliceCount.slices.vn_fintech_hard_negative_stress_test.sample_count = 0;
  assert.equal(utils.isUsableReport(zeroSliceCount), false);

  const negativeSliceCount = cloneReal();
  negativeSliceCount.slices.vn_fintech_hard_negative_stress_test.benign_count = -1;
  assert.equal(utils.isUsableReport(negativeSliceCount), false);

  const invalidPrecision = cloneReal();
  invalidPrecision.slices.cross_domain_public_split.baseline_lexical.precision_at_k =
    "bad";
  assert.equal(utils.isUsableReport(invalidPrecision), false);

  const invalidThreatCoverage = cloneReal();
  invalidThreatCoverage.slices.vn_fintech_hard_negative_stress_test.brandshield_multimodal.threat_coverage_recall =
    null;
  assert.equal(utils.isUsableReport(invalidThreatCoverage), false);

  const nanLatency = cloneReal();
  nanLatency.slices.cross_domain_public_split.brandshield_multimodal.median_latency_ms =
    Number.NaN;
  assert.equal(utils.isUsableReport(nanLatency), false);
});

test("getBenchmarkSliceView() and buildBenchmarkChartData() handle all 3 views and omit null Precision@K", () => {
  const overall = utils.getBenchmarkSliceView(realBenchmark, "overall");
  assert.equal(overall.key, "overall");
  assert.equal(overall.sampleCount, 131);
  assert.equal(
    utils.formatBenchmarkPct(overall.multimodal.precision_at_k),
    overall.multimodal.precision_at_k === null
      ? "N/A"
      : `${(overall.multimodal.precision_at_k * 100).toFixed(1)}%`
  );
  assert.equal(utils.formatBenchmarkPct(overall.baseline.precision_at_k), "N/A");

  const overallChart = plain(
    utils.buildBenchmarkChartData(overall.baseline, overall.multimodal)
  );
  const expectedOverallMetrics = [
    ...(overall.baseline.precision_at_k !== null ||
    overall.multimodal.precision_at_k !== null
      ? ["Precision@K (%)"]
      : []),
    "Threat Coverage (%)",
    "Recall (%)",
    "False Takedown Risk (%)",
    "Abstain Rate (%)",
  ];
  assert.deepEqual(
    overallChart.map((row) => row.metric),
    expectedOverallMetrics
  );

  const nonNullPrecision = cloneReal();
  nonNullPrecision.metrics_comparison.brandshield_multimodal.precision_at_k = 1.0;
  const nonNullChart = plain(
    utils.buildBenchmarkChartData(
      nonNullPrecision.metrics_comparison.baseline_lexical,
      nonNullPrecision.metrics_comparison.brandshield_multimodal
    )
  );
  assert.deepEqual(nonNullChart[0], {
    metric: "Precision@K (%)",
    Baseline: null,
    BrandShield: 100,
  });

  const crossDomain = utils.getBenchmarkSliceView(
    realBenchmark,
    "cross_domain_public_split"
  );
  assert.equal(crossDomain.key, "cross_domain_public_split");
  assert.equal(crossDomain.sampleCount, 99);
  assert.equal(crossDomain.impostorCount, 32);
  const crossChart = plain(
    utils.buildBenchmarkChartData(crossDomain.baseline, crossDomain.multimodal)
  );
  const crossThreatRow = crossChart.find((r) => r.metric === "Threat Coverage (%)");
  assert.deepEqual(crossThreatRow, {
    metric: "Threat Coverage (%)",
    Baseline: 0,
    BrandShield: Math.round((crossDomain.multimodal.threat_coverage_recall ?? 0) * 1000) / 10,
  });

  const vnFintech = utils.getBenchmarkSliceView(
    realBenchmark,
    "vn_fintech_hard_negative_stress_test"
  );
  assert.equal(vnFintech.key, "vn_fintech_hard_negative_stress_test");
  assert.equal(vnFintech.sampleCount, 32);
  assert.equal(utils.formatBenchmarkPct(vnFintech.multimodal.precision_at_k), "N/A");
  assert.equal(
    utils.formatBenchmarkPct(vnFintech.multimodal.threat_coverage_recall),
    "100.0%"
  );

  // When both baseline and BrandShield precision_at_k are null, omit the Precision@K row instead of drawing 0%.
  const vnChart = plain(
    utils.buildBenchmarkChartData(vnFintech.baseline, vnFintech.multimodal)
  );
  assert.deepEqual(
    vnChart.map((row) => row.metric),
    [
      "Threat Coverage (%)",
      "Recall (%)",
      "False Takedown Risk (%)",
      "Abstain Rate (%)",
    ]
  );
  assert.deepEqual(vnChart[0], {
    metric: "Threat Coverage (%)",
    Baseline: 0,
    BrandShield: 100,
  });

  // Missing slice falls back safely to overall.
  const withoutSlices = cloneReal();
  delete withoutSlices.slices;
  const fallback = utils.getBenchmarkSliceView(
    withoutSlices,
    "vn_fintech_hard_negative_stress_test"
  );
  assert.equal(fallback.key, "overall");
  assert.equal(fallback.sampleCount, 131);
});

test("shared/api_contract.json includes 2-slice schema and stays byte-identical to frontend/src/data/api_contract.json", () => {
  const sharedRaw = fs.readFileSync(
    path.join(repoRoot, "shared", "api_contract.json"),
    "utf8"
  );
  const frontendRaw = fs.readFileSync(
    path.join(frontendDir, "src", "data", "api_contract.json"),
    "utf8"
  );
  assert.equal(frontendRaw, sharedRaw);

  const parsed = JSON.parse(sharedRaw);
  const bench = parsed.mock_data.benchmark;
  assert.equal(bench.is_mock_preview, true);
  assert.equal(typeof bench.dataset_summary.visual_evaluated_samples, "number");
  assert.equal(
    typeof bench.metrics_comparison.brandshield_multimodal.threat_coverage_recall,
    "number"
  );
  assert.ok(bench.slices.cross_domain_public_split);
  assert.ok(bench.slices.vn_fintech_hard_negative_stress_test);
  assert.equal(utils.isUsableReport(bench), true);
});

test("benchmark/page.tsx renders Tabs slice switcher, updates KPIs/chart, hides Mock Preview when live, and keeps no-mock-fallback guard", async () => {
  const pageSrc = fs.readFileSync(
    path.join(frontendDir, "src", "app", "benchmark", "page.tsx"),
    "utf8"
  );
  assert.match(pageSrc, /@\/components\/ui\/tabs/);
  assert.match(pageSrc, /TabsList/);
  assert.match(pageSrc, /TabsTrigger/);
  assert.match(pageSrc, /Không hiển thị dữ liệu mẫu thay cho kết quả thật/);

  function mountPage({ initialReport, initialStatus }) {
    const slots = [];
    let cursor = 0;
    const react = {
      useState(initial) {
        const i = cursor++;
        if (!(i in slots)) {
          if (i === 0) slots[i] = initialReport;
          else if (i === 1) slots[i] = initialStatus;
          else slots[i] = typeof initial === "function" ? initial() : initial;
        }
        return [
          slots[i],
          (next) => {
            slots[i] = typeof next === "function" ? next(slots[i]) : next;
          },
        ];
      },
      useEffect() {},
    };

    const Page = loadTs("src/app/benchmark/page.tsx", {
      react,
      "react/jsx-runtime": {
        jsx: (type, props) => ({ type, props }),
        jsxs: (type, props) => ({ type, props }),
        Fragment: "Fragment",
      },
      recharts: new Proxy({}, { get: (_t, k) => String(k) }),
      "@/components/ui/badge": { Badge: "Badge" },
      "@/components/ui/card": {
        Card: "Card",
        CardContent: "CardContent",
        CardHeader: "CardHeader",
        CardTitle: "CardTitle",
      },
      "@/components/ui/table": {
        Table: "Table",
        TableBody: "TableBody",
        TableCell: "TableCell",
        TableHead: "TableHead",
        TableHeader: "TableHeader",
        TableRow: "TableRow",
      },
      "@/components/ui/tabs": {
        Tabs: "Tabs",
        TabsList: "TabsList",
        TabsTrigger: "TabsTrigger",
      },
      "@/components/shared/verdict-badge": { VerdictBadge: "VerdictBadge" },
      "@/lib/api": { getBenchmark: async () => realBenchmark, USE_MOCK: false },
      "@/lib/benchmark-utils": utils,
      "@/lib/mock-data": { MOCK_BENCHMARK: {} },
    }).default;

    const render = () => {
      cursor = 0;
      return Page();
    };
    return { render };
  }

  // Error state never falls back to MOCK_BENCHMARK
  const errorMounted = mountPage({ initialReport: null, initialStatus: "error" });
  const errorText = collectText(errorMounted.render());
  assert.match(errorText, /Không thể tải báo cáo benchmark/);
  assert.match(errorText, /Không hiển thị dữ liệu mẫu thay cho kết quả thật/);
  assert.doesNotMatch(errorText, /Biểu đồ đối sánh chỉ số/);

  // Live 131-sample report hides Mock Preview banner and switches Tabs slices
  const liveMounted = mountPage({
    initialReport: realBenchmark,
    initialStatus: "ready",
  });
  let tree = liveMounted.render();
  let text = collectText(tree);
  assert.doesNotMatch(text, /Mock Preview/);
  assert.doesNotMatch(text, /Bản xem trước minh họa/);
  assert.match(text, /Tổng hợp \(131\)/);
  assert.match(text, /Cross-Domain Public Split \(99\)/);
  assert.match(text, /VN Fintech Stress-Test \(32\)/);
  const expectedOverallCov = utils.formatBenchmarkPct(
    realBenchmark.metrics_comparison.brandshield_multimodal.threat_coverage_recall
  );
  assert.match(text, new RegExp(expectedOverallCov.replace(".", "\\.")));

  const tabsNode = collectNodes(tree).find((n) => n.type === "Tabs");
  assert.ok(tabsNode, "Tabs slice switcher must be rendered");
  tabsNode.props.onValueChange("vn_fintech_hard_negative_stress_test");

  tree = liveMounted.render();
  text = collectText(tree);
  assert.match(
    text,
    /Biểu đồ đối sánh chỉ số \(%\) — VN Fintech Hard-Negative Stress-Test/
  );
  assert.match(text, /100\.0%/);
  const barChart = collectNodes(tree).find((n) => n.type === "BarChart");
  assert.deepEqual(
    plain(barChart.props.data).map((d) => d.metric),
    [
      "Threat Coverage (%)",
      "Recall (%)",
      "False Takedown Risk (%)",
      "Abstain Rate (%)",
    ]
  );
});
