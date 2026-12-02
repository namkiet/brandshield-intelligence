import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import test from "node:test";
import ts from "typescript";

const frontendDir = path.resolve(import.meta.dirname, "..");

function readFrontend(relPath) {
  return fs.readFileSync(path.join(frontendDir, relPath), "utf8");
}

test("K2.2 HITL approval syncs full CaseReview and supports analyst identity", () => {
  const providerSrc = readFrontend("src/components/providers/app-provider.tsx");
  const pageSrc = readFrontend("src/app/cases/[id]/page.tsx");

  assert.match(providerSrc, /updateCaseReview:\s*\(caseId:\s*string,\s*review:\s*CaseReview\)/);
  assert.match(providerSrc, /bs_mock_reviews/);

  assert.match(pageSrc, /const res = await reviewCase\(/);
  assert.match(pageSrc, /updateCaseReview\(item\.case_id,\s*res\.review\)/);
  assert.match(pageSrc, /id="reviewed-by"/);
  assert.match(pageSrc, /Xác nhận giả mạo/);
  assert.match(pageSrc, /Không phải mạo danh/);
  assert.match(pageSrc, /Theo dõi thêm/);
});

test("K2.2 Evidence Pack export (.PDF and .JSON) & Vietnamese fonts exist", () => {
  const pageSrc = readFrontend("src/app/cases/[id]/page.tsx");
  const packSrc = readFrontend("src/lib/evidence-pack.ts");

  assert.match(pageSrc, /downloadEvidencePdf/);
  assert.match(pageSrc, /downloadEvidenceJson/);
  assert.match(pageSrc, /Tải Evidence Pack \(\.PDF\)/);
  assert.match(pageSrc, /Tải Evidence Pack \(\.JSON\)/);

  assert.match(packSrc, /Evidence_Pack_\$\{item\.case_id\}\.pdf/);
  assert.match(packSrc, /Evidence_Pack_\$\{item\.case_id\}\.json/);
  assert.match(packSrc, /Chưa phát hiện dấu hiệu giả mạo thương hiệu/);
  assert.match(packSrc, /sha256_hash/);
  assert.doesNotMatch(packSrc, /Visual Brand ONNX/);
  assert.match(packSrc, /Visual Brand SigLIP 2/);

  assert.ok(fs.existsSync(path.join(frontendDir, "public/fonts/bs-regular.ttf")));
  assert.ok(fs.existsSync(path.join(frontendDir, "public/fonts/bs-bold.ttf")));
});

test("K2.2 PDF Evidence Pack draws biometric_bbox on Case 4 with distinct color", async () => {
  const packSrc = readFrontend("src/lib/evidence-pack.ts");
  const compiled = ts.transpileModule(packSrc, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;

  const drawnBoxes = [];
  const drawnLabels = [];
  const ctx = {
    fillStyle: "",
    strokeStyle: "",
    lineWidth: 0,
    font: "",
    drawImage() {},
    fillRect() {},
    strokeRect(x, y, w, h) {
      drawnBoxes.push({ x, y, w, h, stroke: this.strokeStyle });
    },
    measureText(text) {
      return { width: text.length * 8 };
    },
    fillText(text) {
      drawnLabels.push(text);
    },
  };

  class MockImage {
    naturalWidth = 1000;
    naturalHeight = 500;
    set src(_val) {
      queueMicrotask(() => this.onload?.());
    }
  }

  const exports = {};
  const module = { exports };
  vm.runInNewContext(compiled, {
    module,
    exports,
    require(name) {
      if (name === "@/lib/api") return { resolveArtifactUrl: (u) => u };
      if (name === "@/lib/utils") {
        return {
          clampNormalizedBbox: (b) => ({
            ...b,
            pushLabelBelow: b.y < 0.06,
            alignRight: b.x > 0.72,
          }),
          defangUrl: (u) => u,
          formatTimeUtc7: (v) => v ?? "—",
          getDisplayUrl: (u) => u,
        };
      }
      throw new Error(`Unexpected module: ${name}`);
    },
    fetch: async () => ({ ok: true, blob: async () => ({}) }),
    URL: { createObjectURL: () => "blob:mock", revokeObjectURL() {} },
    Image: MockImage,
    document: {
      createElement: () => ({
        width: 0,
        height: 0,
        getContext: () => ctx,
        toDataURL: () => "data:image/png;base64,MOCK",
      }),
    },
  });

  const case4 = {
    case_id: "case_20261127_004",
    capture: { status: "OK", screenshot_url: "/mock-assets/screenshots/case_004.png" },
    decision: { verdict: "IMPOSTOR_SUSPECTED" },
    signals: {
      layer2_visual: {
        brand_domain_mismatch: true,
        logo_bbox: { x: 0.058, y: 0.06, w: 0.03, h: 0.06, label: "BRAND MISMATCH", confidence: 0.88 },
      },
      layer3_intention: {
        form_bbox: { x: 0.55, y: 0.18, w: 0.37, h: 0.8, label: "CREDENTIAL FORM", confidence: 0.93 },
        biometric_bbox: { x: 0.235, y: 0.62, w: 0.14, h: 0.24, label: "BIOMETRIC CAMERA", confidence: 0.9 },
      },
    },
  };

  const dataUrl = await module.exports.renderScreenshotWithBboxes(case4);
  assert.equal(dataUrl, "data:image/png;base64,MOCK");
  assert.equal(drawnBoxes.length, 3);
  assert.deepEqual(
    drawnBoxes.map((b) => b.stroke),
    ["#ef4444", "#f59e0b", "#e11d48"]
  );
  assert.deepEqual(drawnLabels, [
    "BRAND MISMATCH 88%",
    "CREDENTIAL FORM 93%",
    "BIOMETRIC CAMERA 90%",
  ]);
});

test("K2.2 Case Detail uses full-viewport 2-column SecOps workbench with forensic tools", () => {
  const pageSrc = readFrontend("src/app/cases/[id]/page.tsx");
  const viewerSrc = readFrontend("src/components/cases/visual-evidence-viewer.tsx");

  assert.match(pageSrc, /lg:grid-cols-\[minmax\(0,1fr\)_360px\]/);
  assert.match(pageSrc, /lg:sticky/);
  assert.doesNotMatch(pageSrc, /<Tabs\b/);
  assert.match(pageSrc, /VisualEvidenceViewer/);
  assert.match(pageSrc, /AiTierScoresContent/);
  assert.match(pageSrc, /EvidenceSummaryInline/);
  assert.match(pageSrc, /Chọn hồ sơ trong hàng đợi/);
  assert.match(pageSrc, /Ca chờ duyệt tiếp/);
  assert.match(viewerSrc, /Phóng to/);
});
