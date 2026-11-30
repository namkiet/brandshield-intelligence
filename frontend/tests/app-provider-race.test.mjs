import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import test from "node:test";
import ts from "typescript";

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((yes, no) => { resolve = yes; reject = no; });
  return { promise, resolve, reject };
}

function mountProvider() {
  const slots = [];
  const effects = [];
  const requests = [];
  let cursor = 0;
  const react = {
    createContext: () => ({ Provider: "provider" }),
    useState(initial) {
      const index = cursor++;
      if (!(index in slots)) slots[index] = initial;
      return [slots[index], (next) => {
        slots[index] = typeof next === "function" ? next(slots[index]) : next;
      }];
    },
    useRef(initial) {
      const index = cursor++;
      return slots[index] ??= { current: initial };
    },
    useCallback: (callback) => callback,
    useEffect: (effect) => { effects.push(effect); },
    createElement: (type, props) => ({ type, props }),
  };
  const source = fs.readFileSync(new URL("../src/components/providers/app-provider.tsx", import.meta.url), "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      jsx: ts.JsxEmit.React,
      target: ts.ScriptTarget.ES2020,
      esModuleInterop: true,
    },
  }).outputText;
  const exports = {};
  vm.runInNewContext(compiled, {
    exports,
    Error,
    require(name) {
      if (name === "react") return react;
      if (name === "@/lib/mock-data") return { INITIAL_MOCK_CASES: [] };
      if (name === "@/lib/api") return {
        USE_MOCK: false,
        checkHealth: async () => ({}),
        getCases() {
          const request = deferred();
          requests.push(request);
          return request.promise;
        },
      };
      throw new Error(`Unexpected module: ${name}`);
    },
    window: { localStorage: { getItem: () => null } },
    document: { documentElement: { dataset: {} } },
  });
  const state = () => {
    cursor = 0;
    return exports.AppProvider({ children: null }).props.value;
  };
  state();
  effects[0]();
  const settle = async (index, items) => {
    requests[index].resolve({ items, total: items.length, limit: 100, offset: 0 });
    await new Promise(setImmediate);
    return state();
  };
  return { state, requests, settle };
}

const item = (id, status = "PENDING_REVIEW") => ({ case_id: id, review: { status } });

test("delayed initial queue cannot erase a new scan or its selection", async () => {
  const app = mountProvider();
  const scan = item("new-scan");
  app.state().upsertCase(scan);
  app.state().setActiveScan(scan);
  const state = await app.settle(0, []);
  assert.deepEqual(Array.from(state.cases, (c) => c.case_id), ["new-scan"]);
  assert.equal(state.activeScan, scan);
});

test("delayed snapshot preserves upsert and review mutations, including an unloaded case", async () => {
  const app = mountProvider();
  const updated = { ...item("existing"), marker: "newer" };
  app.state().upsertCase(updated);
  app.state().updateCaseReview("existing", { status: "CONFIRMED_IMPOSTOR" });
  app.state().updateCaseReview("unloaded", { status: "MARKED_BENIGN" });
  const state = await app.settle(0, [item("existing"), item("unloaded")]);
  assert.equal(state.cases[0].marker, "newer");
  assert.equal(state.cases[0].review.status, "CONFIRMED_IMPOSTOR");
  assert.equal(state.cases[1].review.status, "MARKED_BENIGN");
});

test("refresh preserves a valid selection and replaces it only when missing", async () => {
  const app = mountProvider();
  await app.settle(0, [item("first"), item("selected")]);
  app.state().setActiveScan(app.state().cases[1]);
  const refresh = app.state().refreshCases();
  const selected = { ...item("selected"), marker: "server update" };
  await app.settle(1, [item("first"), selected]);
  await refresh;
  assert.equal(app.state().activeScan, selected);
  const next = app.state().refreshCases();
  await app.settle(2, [item("replacement")]);
  await next;
  assert.equal(app.state().activeScan.case_id, "replacement");
});

test("only the latest refresh may publish results, errors, or loading state", async () => {
  const app = mountProvider();
  const refresh = app.state().refreshCases();
  await app.settle(1, [item("latest")]);
  await refresh;
  app.requests[0].reject(new Error("stale request failed"));
  await new Promise(setImmediate);
  assert.equal(app.state().cases[0].case_id, "latest");
  assert.equal(app.state().casesError, null);
  assert.equal(app.state().casesLoading, false);
});

test("an earlier success cannot clear loading or replace a newer request", async () => {
  const app = mountProvider();
  const refresh = app.state().refreshCases();
  await app.settle(0, [item("stale")]);
  assert.equal(app.state().cases.length, 0);
  assert.equal(app.state().casesLoading, true);
  await app.settle(1, [item("latest")]);
  await refresh;
  assert.equal(app.state().cases[0].case_id, "latest");
  assert.equal(app.state().casesLoading, false);
});

test("a current failure is surfaced and leaves local state intact", async () => {
  const app = mountProvider();
  app.state().upsertCase(item("local"));
  app.requests[0].reject(new Error("API unavailable"));
  await new Promise(setImmediate);
  assert.equal(app.state().cases[0].case_id, "local");
  assert.equal(app.state().casesError, "API unavailable");
  assert.equal(app.state().casesLoading, false);
});
