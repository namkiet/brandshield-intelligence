import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import test from "node:test";
import ts from "typescript";

const root = path.resolve(import.meta.dirname, "..");
const contract = JSON.parse(fs.readFileSync(path.join(root, "src/data/api_contract.json"), "utf8"));
const records = Array.from({ length: 235 }, (_, i) => ({
  ...contract.mock_data.cases[0], case_id: `case_${i}`,
}));
const summary_counts = { IMPOSTOR_SUSPECTED: 200, ABSTAIN_NEEDS_REVIEW: 30, BENIGN: 5 };
const page = (offset, limit, total = records.length) => ({
  total, limit, offset, summary_counts, items: records.slice(offset, Math.min(offset + limit, total)),
});
const placeholders = new Proxy({ __esModule: true, default: "Link" }, {
  get: (target, key) => target[key] ?? String(key),
});

function load(rel, dependencies, globals = {}) {
  const source = fs.readFileSync(path.join(root, rel), "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, jsx: ts.JsxEmit.ReactJSX, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const module = { exports: {} };
  vm.runInNewContext(compiled, {
    module, exports: module.exports,
    require: (name) => dependencies[name] ?? placeholders,
    process: { env: { NEXT_PUBLIC_USE_MOCK: "false" } },
    AbortController, URLSearchParams, Error, setTimeout, clearTimeout, ...globals,
  });
  return module.exports;
}

function apiWith(fetch, mock = false) {
  return load("src/lib/api.ts", {
    "@/lib/mock-data": { INITIAL_MOCK_CASES: records },
  }, { fetch, process: { env: { NEXT_PUBLIC_USE_MOCK: String(mock) } } });
}

// Exercise the real components' hooks and handlers without adding a DOM test dependency.
function renderPage(rel, api, initialId = "case_150") {
  const slots = [];
  let cursor = 0, dirty = false, effects = [], tree, id = initialId, cached = [];
  const react = {
    useState(initial) {
      const index = cursor++;
      if (!(index in slots)) slots[index] = typeof initial === "function" ? initial() : initial;
      return [slots[index], (next) => {
        const value = typeof next === "function" ? next(slots[index]) : next;
        if (!Object.is(value, slots[index])) { slots[index] = value; dirty = true; }
      }];
    },
    useRef(initial) {
      const index = cursor++;
      if (!(index in slots)) slots[index] = { current: initial };
      return slots[index];
    },
    useEffect(effect, deps) {
      const index = cursor++;
      const previous = slots[index];
      if (!previous || deps.some((value, i) => !Object.is(value, previous.deps[i]))) {
        effects.push(() => {
          previous?.cleanup?.();
          slots[index] = { deps, cleanup: effect() };
        });
      }
    },
  };
  const upsertCase = (item) => {
    cached = [item, ...cached.filter((entry) => entry.case_id !== item.case_id)];
    dirty = true;
  };
  const Component = load(rel, {
    react,
    "react/jsx-runtime": { jsx: (type, props) => ({ type, props }), jsxs: (type, props) => ({ type, props }) },
    "next/navigation": { useParams: () => ({ id }) },
    "@/lib/api": api,
    "@/components/providers/app-provider": {
      useAppState: () => ({ cases: cached, upsertCase, setActiveScan() {} }),
    },
    "@/lib/mock-data": { SOURCE_META: {}, SIMULATED_FEED_PRESETS: [] },
    "@/lib/utils": {
      getDisplayUrl: (url) => url,
      parseUrlParts: (url) => ({ host: new URL(url).host, path: new URL(url).pathname }),
      formatTimeUtc7: (value) => value,
    },
  }).default;
  const render = () => {
    let count = 0;
    do {
      assert.ok(++count < 20, "component must settle without an effect loop");
      dirty = false; cursor = 0; effects = [];
      tree = Component();
      effects.forEach((run) => run());
    } while (dirty);
    return tree;
  };
  const nodes = (node) => {
    if (!node || typeof node !== "object") return [];
    if (Array.isArray(node)) return node.flatMap((child) => nodes(child));
    return [node, ...nodes(node.props?.children)];
  };
  const text = (node) => {
    if (node == null || typeof node === "boolean") return "";
    if (typeof node !== "object") return String(node);
    if (Array.isArray(node)) return node.map(text).join("");
    return text(node.props?.children);
  };
  render();
  return {
    render, nodes: () => nodes(tree), text: () => text(tree),
    async settle() { await new Promise(setImmediate); render(); },
    navigate(nextId) { id = nextId; render(); },
    button(label) { return nodes(tree).find((node) => node.type === "Button" && text(node) === label); },
    select(label, value) {
      nodes(tree).find((node) => node.type === "select" && node.props["aria-label"] === label).props.onChange({ target: { value } });
      render();
    },
  };
}

test("deep-link lookup follows API offsets/limits beyond 100 without inventing a GET-by-ID route", async () => {
  const requests = [];
  const api = apiWith(async (input) => {
    const url = new URL(input); requests.push(url);
    return Response.json(page(Number(url.searchParams.get("offset")), 80));
  });
  assert.equal((await api.findCaseById("case_170")).case_id, "case_170");
  assert.deepEqual(requests.map((url) => Number(url.searchParams.get("offset"))), [0, 80, 160]);
  assert.ok(requests.every((url) => url.pathname === "/api/v1/cases"));
  requests.length = 0;
  assert.equal(await api.findCaseById("missing"), null);
  assert.equal(requests.length, 3);
});

test("lookup surfaces failed/incomplete pages and stops when aborted", async () => {
  let calls = 0;
  const api = apiWith(async () => ++calls === 1
    ? Response.json(page(0, 100))
    : new Response('{"detail":"Backend unavailable"}', { status: 503 }));
  await assert.rejects(api.findCaseById("case_170"), /Backend unavailable/);
  const stalled = apiWith(async () => Response.json({ ...page(0, 100), items: [] }));
  await assert.rejects(stalled.findCaseById("missing"), /could not advance/);
  const controller = new AbortController(); controller.abort();
  calls = 0;
  await assert.rejects(api.findCaseById("missing", controller.signal), { name: "AbortError" });
  assert.equal(calls, 0);
});

test("mock API also slices its page instead of returning every item", async () => {
  const result = await apiWith(() => assert.fail("mock mode must not fetch"), true).getCases({ limit: 20, offset: 100 });
  assert.equal(result.total, 235);
  assert.equal(result.items.length, 20);
  assert.equal(result.items[0].case_id, "case_100");
});

test("queue navigation uses API metadata, keeps scoped counts, and resets server filters to page one", async () => {
  const requests = [];
  const api = apiWith(async (input) => {
    const url = new URL(input); requests.push(url);
    return Response.json(page(Number(url.searchParams.get("offset")), 40, 95));
  });
  const ui = renderPage("src/app/cases/page.tsx", api);
  assert.equal(ui.button("Trang tiếp").props.disabled, true);
  await ui.settle();
  assert.match(ui.text(), /1–40 \/ 95/);
  assert.match(ui.text(), /chỉ trang API hiện tại/);
  assert.match(ui.text(), /tìm kiếm chỉ áp dụng trong trang/);
  const charts = ui.nodes().filter((node) => typeof node.type === "function" && node.type.name === "DonutSummaryCard");
  assert.deepEqual(charts.map((node) => node.props.total), [235, 40, 40]);
  assert.equal(ui.button("Trang trước").props.disabled, true);
  ui.button("Trang tiếp").props.onClick(); ui.render(); await ui.settle();
  assert.match(ui.text(), /41–80 \/ 95/);
  ui.button("Trang tiếp").props.onClick(); ui.render(); await ui.settle();
  assert.match(ui.text(), /81–95 \/ 95/);
  assert.equal(ui.button("Trang tiếp").props.disabled, true);
  ui.button("Trang trước").props.onClick(); ui.render(); await ui.settle();
  assert.equal(requests.at(-1).searchParams.get("offset"), "40");
  ui.select("Lọc theo kết luận AI", "BENIGN"); await ui.settle();
  assert.equal(Number(requests.at(-1).searchParams.get("offset")), 0);
  assert.equal(requests.at(-1).searchParams.get("verdict"), "BENIGN");
  ui.select("Lọc theo trạng thái duyệt", "PENDING"); await ui.settle();
  assert.equal(requests.at(-1).searchParams.get("review_status"), "PENDING");
  const requestCount = requests.length;
  ui.nodes().find((node) => node.type === "Input").props.onChange({ target: { value: "no-match-in-page" } });
  ui.render();
  assert.equal(requests.length, requestCount);
  assert.equal(ui.button("Trang tiếp").props.disabled, false);
  assert.match(ui.text(), /0 trong trang \/ 95/);
});

test("queue handles an empty response and returns to a valid page when the API total shrinks", async () => {
  let total = 60;
  const requests = [];
  const api = apiWith(async (input) => {
    const offset = Number(new URL(input).searchParams.get("offset"));
    requests.push(offset);
    return Response.json(page(offset, 50, total));
  });
  const ui = renderPage("src/app/cases/page.tsx", api);
  await ui.settle();
  total = 0;
  ui.button("Trang tiếp").props.onClick(); ui.render(); await ui.settle(); await ui.settle();
  assert.deepEqual(requests, [0, 50, 0]);
  assert.match(ui.text(), /0–0 \/ 0/);
  assert.equal(ui.button("Trang trước").props.disabled, true);
  assert.equal(ui.button("Trang tiếp").props.disabled, true);
});

test("queue errors allow retry and stale page responses cannot replace a newer filter", async () => {
  const pending = [];
  const api = apiWith((url, options) => new Promise((resolve) => pending.push({ url, options, resolve })));
  const ui = renderPage("src/app/cases/page.tsx", api);
  ui.select("Lọc theo kết luận AI", "BENIGN");
  assert.equal(pending[0].options.signal.aborted, true);
  pending[1].resolve(new Response("temporarily offline", { status: 502 }));
  await ui.settle();
  assert.match(ui.text(), /temporarily offline/);
  assert.equal(ui.button("Trang tiếp").props.disabled, true);
  ui.button("Thử tải lại").props.onClick(); ui.render();
  pending[2].resolve(Response.json(page(0, 50, 2))); await ui.settle();
  pending[0].resolve(Response.json(page(0, 50, 135))); await ui.settle();
  assert.match(ui.text(), /1–2 \/ 2/);
  assert.doesNotMatch(ui.text(), /1–50 \/ 135/);
});

test("detail restarts missing-case lookup on route changes and distinguishes API failure from absence", async () => {
  let fail = false;
  const api = apiWith(async (input) => fail
    ? new Response("lookup offline", { status: 502 })
    : Response.json(page(Number(new URL(input).searchParams.get("offset")), 100)));
  const ui = renderPage("src/app/cases/[id]/page.tsx", api, "missing");
  assert.match(ui.text(), /Đang tải chi tiết/);
  await ui.settle();
  assert.match(ui.text(), /Không tìm thấy hồ sơ/);
  ui.navigate("case_170"); await ui.settle();
  assert.equal(ui.nodes()[0].props.item.case_id, "case_170");
  fail = true; ui.navigate("another-missing"); await ui.settle();
  assert.match(ui.text(), /lookup offline/);
  assert.doesNotMatch(ui.text(), /Không tìm thấy hồ sơ/);
  fail = false; ui.button("Thử tải lại").props.onClick(); ui.render(); await ui.settle();
  assert.match(ui.text(), /Không tìm thấy hồ sơ/);
});

test("remounting CasesPage reuses fresh cache without refetching and revalidates in background on mutation", async () => {
  let fetches = 0;
  let version = 0;
  const cached = [];
  const api = apiWith(async (input) => {
    fetches += 1;
    const url = new URL(input);
    return Response.json(page(Number(url.searchParams.get("offset")), 50, 10));
  });

  // Use a single loaded module so module-level casesPageCache persists across remounts.
  let activeSlots = [];
  let cursor = 0, dirty = false, effects = [], tree;
  const react = {
    useState(initial) {
      const index = cursor++;
      if (!(index in activeSlots)) activeSlots[index] = typeof initial === "function" ? initial() : initial;
      return [activeSlots[index], (next) => {
        const value = typeof next === "function" ? next(activeSlots[index]) : next;
        if (!Object.is(value, activeSlots[index])) { activeSlots[index] = value; dirty = true; }
      }];
    },
    useRef(initial) {
      const index = cursor++;
      if (!(index in activeSlots)) activeSlots[index] = { current: initial };
      return activeSlots[index];
    },
    useEffect(effect, deps) {
      const index = cursor++;
      const previous = activeSlots[index];
      if (!previous || deps.some((value, i) => !Object.is(value, previous.deps[i]))) {
        effects.push(() => { previous?.cleanup?.(); activeSlots[index] = { deps, cleanup: effect() }; });
      }
    },
  };
  const Comp = load("src/app/cases/page.tsx", {
    react,
    "react/jsx-runtime": { jsx: (type, props) => ({ type, props }), jsxs: (type, props) => ({ type, props }) },
    "@/lib/api": api,
    "@/components/providers/app-provider": {
      useAppState: () => ({ cases: cached, casesTotal: null, summaryCounts: null, casesVersion: version, upsertCase() {}, setActiveScan() {} }),
    },
    "@/lib/mock-data": { SOURCE_META: {}, SIMULATED_FEED_PRESETS: [] },
    "@/lib/utils": {
      getDisplayUrl: (url) => url,
      parseUrlParts: (url) => ({ host: new URL(url).host, path: new URL(url).pathname }),
      formatTimeUtc7: (value) => value,
    },
  }).default;
  const textOf = (node) => {
    if (node == null || typeof node === "boolean") return "";
    if (typeof node !== "object") return String(node);
    if (Array.isArray(node)) return node.map(textOf).join("");
    return textOf(node.props?.children);
  };
  const runRender = () => {
    do { dirty = false; cursor = 0; effects = []; tree = Comp(); effects.forEach((run) => run()); } while (dirty);
    return textOf(tree);
  };

  // First mount fetches once.
  runRender();
  assert.equal(fetches, 1);
  await new Promise(setImmediate);
  assert.match(runRender(), /1–10 \/ 10/);

  // Remount with fresh cache -> instant render, zero extra fetch.
  activeSlots = [];
  assert.match(runRender(), /1–10 \/ 10/);
  assert.equal(fetches, 1);

  // Mutation bumps version -> remount still shows cached data immediately (no spinner), then revalidates in background.
  version = 1;
  activeSlots = [];
  const textDuringRevalidate = runRender();
  assert.match(textDuringRevalidate, /1–10 \/ 10/);
  assert.doesNotMatch(textDuringRevalidate, /Đang tải trang/);
  assert.equal(fetches, 2);
  await new Promise(setImmediate);
  assert.match(runRender(), /1–10 \/ 10/);
});
