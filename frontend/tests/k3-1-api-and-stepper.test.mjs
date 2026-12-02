import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import test from "node:test";
import ts from "typescript";

const root = path.resolve(import.meta.dirname, "..");

function loadTs(rel, dependencies, globals = {}) {
  const source = fs.readFileSync(path.join(root, rel), "utf8");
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
    AbortController,
    DOMException,
    URLSearchParams,
    Error,
    Response,
    setTimeout,
    clearTimeout,
    ...globals,
  });
  return module.exports;
}

function loadApi(fetchImpl) {
  return loadTs(
    "src/lib/api.ts",
    {
      "@/lib/mock-data": {
        INITIAL_MOCK_CASES: [],
        MOCK_BENCHMARK: {},
        buildMockScanResult: () => ({}),
      },
    },
    { fetch: fetchImpl }
  );
}

test("api.ts uses 45s default timeout and auto-retries once on HTTP 503", async () => {
  let calls = 0;
  const api = loadApi(async () => {
    calls++;
    if (calls === 1) {
      return new Response('{"detail":"HF Space waking up"}', { status: 503 });
    }
    return Response.json({ ok: true });
  });

  assert.equal(api.DEFAULT_REQUEST_TIMEOUT_MS, 45000);
  const res = await api.fetchWithTimeoutAndRetry(
    "https://example.test/ping",
    {},
    { timeoutMs: 200, retryDelayMs: 5 }
  );
  assert.equal(res.status, 200);
  assert.equal(calls, 2);

  // Persistent 503 stops after 1 retry (2 attempts total)
  calls = 0;
  const always503 = loadApi(async () => {
    calls++;
    return new Response('{"detail":"Still waking"}', { status: 503 });
  });
  const final503 = await always503.fetchWithTimeoutAndRetry(
    "https://example.test/ping",
    {},
    { timeoutMs: 200, retryDelayMs: 5 }
  );
  assert.equal(final503.status, 503);
  assert.equal(calls, 2);
});

test("api.ts rejects with clear Vietnamese 45s timeout error when request hangs", async () => {
  const api = loadApi(
    (_url, init) =>
      new Promise((_resolve, reject) => {
        init.signal.addEventListener("abort", () => {
          reject(new DOMException("Aborted", "AbortError"));
        });
      })
  );

  await assert.rejects(
    api.fetchWithTimeoutAndRetry(
      "https://example.test/slow",
      {},
      { timeoutMs: 20, retryDelayMs: 5 }
    ),
    (err) =>
      err instanceof Error &&
      err.message.includes("45s") &&
      err.message.includes("quá thời gian chờ")
  );
});

test("api.ts preserves caller AbortSignal and does not retry after caller abort", async () => {
  const controller = new AbortController();
  let calls = 0;
  const api = loadApi(async (_url, init) => {
    calls++;
    assert.equal(init.signal.aborted, false);
    controller.abort();
    return new Response('{"detail":"503"}', { status: 503 });
  });

  await assert.rejects(
    api.fetchWithTimeoutAndRetry(
      "https://example.test/cases",
      { signal: controller.signal },
      { timeoutMs: 500, retryDelayMs: 5 }
    ),
    { name: "AbortError" }
  );
  assert.equal(calls, 1);
});

test("reviewCase() and getBenchmark() extract JSON errors via getErrorMessage()", async () => {
  const apiDetail = loadApi(
    async () =>
      new Response(JSON.stringify({ detail: "Case ID không hợp lệ" }), {
        status: 400,
      })
  );
  await assert.rejects(
    apiDetail.reviewCase("case_1", {
      status: "CONFIRMED_IMPOSTOR",
      analyst_note: "",
      reviewed_by: "secops",
    }),
    /Case ID không hợp lệ/
  );

  const apiMessage = loadApi(
    async () =>
      new Response(JSON.stringify({ message: "Benchmark chưa sẵn sàng" }), {
        status: 500,
      })
  );
  await assert.rejects(apiMessage.getBenchmark(), /Benchmark chưa sẵn sàng/);
});

test("OnDemandScanPage renders 4-step Stepper when scanning === true", async () => {
  const slots = [];
  let cursor = 0;
  let tree;
  const pendingScan = new Promise(() => {});

  const react = {
    useState(initial) {
      const i = cursor++;
      if (!(i in slots)) slots[i] = typeof initial === "function" ? initial() : initial;
      return [
        slots[i],
        (next) => {
          slots[i] = typeof next === "function" ? next(slots[i]) : next;
        },
      ];
    },
    useEffect() {},
  };

  const Page = loadTs("src/app/page.tsx", {
    react,
    "react/jsx-runtime": {
      jsx: (type, props) => ({ type, props }),
      jsxs: (type, props) => ({ type, props }),
    },
    "next/link": { __esModule: true, default: "Link" },
    "lucide-react": new Proxy({}, { get: (_t, k) => String(k) }),
    "@/components/providers/app-provider": {
      useAppState: () => ({
        cases: [],
        activeScan: null,
        setActiveScan() {},
        upsertCase() {},
      }),
    },
    "@/components/shared/verdict-badge": { VerdictBadge: "VerdictBadge" },
    "@/components/ui/badge": { Badge: "Badge" },
    "@/components/ui/button": { Button: "Button" },
    "@/components/ui/card": {
      Card: "Card",
      CardContent: "CardContent",
      CardHeader: "CardHeader",
      CardTitle: "CardTitle",
    },
    "@/components/ui/input": { Input: "Input" },
    "@/lib/api": { scanUrl: () => pendingScan },
    "@/lib/mock-data": {
      QUICK_SAMPLE_PILLS: [],
      getConsumerGuidance: () => null,
    },
    "@/lib/utils": { getDisplayUrl: (u) => u },
  }).default;

  const render = () => {
    cursor = 0;
    tree = Page();
  };
  const nodes = (node) => {
    if (!node || typeof node !== "object") return [];
    if (Array.isArray(node)) return node.flatMap(nodes);
    return [node, ...nodes(node.props?.children)];
  };
  const text = (node) => {
    if (node == null || typeof node === "boolean") return "";
    if (typeof node !== "object") return String(node);
    if (Array.isArray(node)) return node.map(text).join("");
    return text(node.props?.children);
  };

  render();
  const form = nodes(tree).find((n) => n.type === "form");
  const urlInput = nodes(tree).find((n) => n.props?.["aria-label"] === "URL cần kiểm tra");
  urlInput.props.onChange({ target: { value: "https://example.com" } });
  render();
  const updatedForm = nodes(tree).find((n) => n.type === "form");
  updatedForm.props.onSubmit({ preventDefault() {} });
  render();

  const renderedText = text(tree);
  assert.match(renderedText, /1\. Sandbox/);
  assert.match(renderedText, /2\. Tier 1\/2\/3/);
  assert.match(renderedText, /3\. Abstain Gate/);
  assert.match(renderedText, /4\. Evidence Summary/);
});
