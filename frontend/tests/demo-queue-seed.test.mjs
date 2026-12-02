import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import vm from "node:vm";
import ts from "typescript";

import {
  normalizeScenarioUrl,
  planHitlReviews,
  planMissingScenarios,
} from "../scripts/seed-demo-queue.mjs";

const frontendDir = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(frontendDir, "..");

function loadTsModule(relPath, dependencies, globals = {}) {
  const source = fs.readFileSync(path.join(frontendDir, relPath), "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      esModuleInterop: true,
    },
  }).outputText;

  const module = { exports: {} };
  vm.runInNewContext(compiled, {
    module,
    exports: module.exports,
    require(name) {
      if (name in dependencies) return dependencies[name];
      throw new Error(`Unexpected require: ${name}`);
    },
    btoa: (str) => Buffer.from(str, "binary").toString("base64"),
    setTimeout,
    clearTimeout,
    ...globals,
  });
  return module.exports;
}

function readContract() {
  return JSON.parse(
    fs.readFileSync(path.join(repoRoot, "shared", "api_contract.json"), "utf8")
  );
}

test("SIMULATED_FEED_PRESETS covers all 8 mock_1–mock_8 URLs with valid ScanSource tags", () => {
  const contract = readContract();
  const mockData = loadTsModule("src/lib/mock-data.ts", {
    "@/data/api_contract.json": contract,
    "@/lib/utils": { parseUrlParts: (u) => ({ host: new URL(u).hostname }) },
  });

  const expectedUrls = contract.mock_data.quick_sample_pills.map((p) => p.url);
  const presetUrls = mockData.SIMULATED_FEED_PRESETS.map((p) => p.url);
  const validSources = new Set(contract.conventions.sources);

  assert.equal(mockData.SIMULATED_FEED_PRESETS.length, 8);
  for (const url of expectedUrls) {
    assert.ok(presetUrls.includes(url), `Missing preset URL: ${url}`);
  }
  for (const preset of mockData.SIMULATED_FEED_PRESETS) {
    assert.ok(validSources.has(preset.source), `Invalid source: ${preset.source}`);
  }
});

test("seed-demo-queue planning helpers normalize index.html and plan scans + HITL reviews idempotently", () => {
  const contract = readContract();
  const pills = contract.mock_data.quick_sample_pills;

  assert.equal(
    normalizeScenarioUrl(
      "https://namkiet.github.io/brandshield-intelligence/case-3-paylater-urgency/index.html"
    ),
    normalizeScenarioUrl(
      "https://namkiet.github.io/brandshield-intelligence/case-3-paylater-urgency/"
    )
  );
  assert.equal(
    normalizeScenarioUrl(
      "https://namkiet.github.io/brandshield-intelligence/case-5-prompt-injection"
    ),
    normalizeScenarioUrl(
      "https://namkiet.github.io/brandshield-intelligence/case-5-prompt-injection/index.html"
    )
  );

  // Existing queue has mock_1, mock_2, mock_3 (index.html), mock_5 (index.html), mock_6, mock_7; missing mock_4, mock_8
  const existingCases = [
    {
      case_id: "case_1",
      scanned_at: "2026-12-02T11:00:00+07:00",
      input_url: pills[0].url,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
    {
      case_id: "case_2",
      scanned_at: "2026-12-02T11:01:00+07:00",
      input_url: pills[1].url,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
    {
      case_id: "case_3",
      scanned_at: "2026-12-02T11:02:00+07:00",
      input_url: `${pills[2].url}index.html`,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
    {
      case_id: "case_5",
      scanned_at: "2026-12-02T11:03:00+07:00",
      input_url: `${pills[4].url}index.html`,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
    {
      case_id: "case_6",
      scanned_at: "2026-12-02T11:04:00+07:00",
      input_url: pills[5].url,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
    {
      case_id: "case_7",
      scanned_at: "2026-12-02T11:05:00+07:00",
      input_url: pills[6].url,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
  ];

  const missingOnly = planMissingScenarios(pills, existingCases);
  assert.deepEqual(
    missingOnly.map((s) => s.id),
    ["mock_4", "mock_8"]
  );
  assert.equal(missingOnly[0].force_rescan, false);

  const withForced = planMissingScenarios(pills, existingCases, {
    forceRescanIds: ["mock_3", "mock_5"],
  });
  assert.deepEqual(
    withForced.map((s) => s.id),
    ["mock_3", "mock_4", "mock_5", "mock_8"]
  );
  assert.equal(withForced.find((s) => s.id === "mock_3").force_rescan, true);

  // Full 8-scenario queue all PENDING -> plans 2 CONFIRMED_IMPOSTOR, 2 MARKED_BENIGN, 1 FOLLOW_UP
  const fullPending = [
    ...existingCases,
    {
      case_id: "case_4",
      scanned_at: "2026-12-02T12:00:00+07:00",
      input_url: pills[3].url,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
    {
      case_id: "case_8",
      scanned_at: "2026-12-02T12:01:00+07:00",
      input_url: pills[7].url,
      review: { status: "PENDING", analyst_note: "", reviewed_by: null },
    },
  ];

  const reviewPlan = planHitlReviews(pills, fullPending);
  assert.equal(reviewPlan.length, 5);
  assert.deepEqual(
    reviewPlan.map((r) => [r.scenario_id, r.case_id, r.status]),
    [
      ["mock_4", "case_4", "CONFIRMED_IMPOSTOR"],
      ["mock_5", "case_5", "CONFIRMED_IMPOSTOR"],
      ["mock_6", "case_6", "MARKED_BENIGN"],
      ["mock_7", "case_7", "MARKED_BENIGN"],
      ["mock_8", "case_8", "FOLLOW_UP"],
    ]
  );

  // Re-running after applying those reviews should plan 0 changes (idempotent)
  const afterReviewed = fullPending.map((c) => {
    const match = reviewPlan.find((r) => r.case_id === c.case_id);
    return match
      ? {
          ...c,
          review: {
            status: match.status,
            analyst_note: match.analyst_note,
            reviewed_by: match.reviewed_by,
          },
        }
      : c;
  });
  assert.equal(planHitlReviews(pills, afterReviewed).length, 0);
});

test("buildEvidencePackPayload and downloadEvidencePdf include reviewed_by and analyst_note for CONFIRMED_IMPOSTOR (Case 4) and MARKED_BENIGN", async () => {
  const capturedPdfs = [];
  const drawnLabels = [];
  const ctx = {
    fillStyle: "",
    strokeStyle: "",
    lineWidth: 0,
    font: "",
    drawImage() {},
    fillRect() {},
    strokeRect() {},
    measureText: (t) => ({ width: t.length * 8 }),
    fillText(text) {
      drawnLabels.push(text);
    },
  };

  class MockImage {
    naturalWidth = 1280;
    naturalHeight = 720;
    set src(_val) {
      queueMicrotask(() => this.onload?.());
    }
  }

  const evidencePack = loadTsModule(
    "src/lib/evidence-pack.ts",
    {
      "@/lib/api": { resolveArtifactUrl: (u) => u },
      "@/lib/utils": {
        clampNormalizedBbox: (b) => ({
          ...b,
          pushLabelBelow: b.y < 0.06,
          alignRight: b.x > 0.72,
        }),
        defangUrl: (u) => u.replace(/^https?/i, "hxxps"),
        formatTimeUtc7: (v) => v ?? "—",
        getDisplayUrl: (u) => u,
      },
      "pdfmake/build/pdfmake": {
        __esModule: true,
        default: {
          addVirtualFileSystem() {},
          addFonts() {},
          createPdf(docDefinition) {
            return {
              download(filename) {
                capturedPdfs.push({ filename, docDefinition });
              },
            };
          },
        },
      },
    },
    {
      fetch: async (url) => {
        if (String(url).includes(".ttf")) {
          return {
            ok: true,
            arrayBuffer: async () => new Uint8Array([1, 2, 3, 4]).buffer,
          };
        }
        return { ok: true, blob: async () => ({}) };
      },
      URL: { createObjectURL: () => "blob:mock", revokeObjectURL() {} },
      Image: MockImage,
      document: {
        createElement: () => ({
          width: 0,
          height: 0,
          getContext: () => ctx,
          toDataURL: () => "data:image/png;base64,MOCKIMG",
        }),
      },
    }
  );

  const confirmedCase4 = {
    case_id: "case_demo_004",
    scanned_at: "2026-12-02T12:00:00+07:00",
    input_url:
      "https://namkiet.github.io/brandshield-intelligence/case-4-partner-bank-biometric/",
    source: "QR_GATEWAY",
    capture: {
      status: "OK",
      final_url:
        "https://namkiet.github.io/brandshield-intelligence/case-4-partner-bank-biometric/",
      redirect_chain: [
        "https://namkiet.github.io/brandshield-intelligence/case-4-partner-bank-biometric/",
      ],
      http_status: 200,
      tls_valid: true,
      tls_issuer: "DigiCert",
      screenshot_url: "/mock-assets/screenshots/case_004.png",
      official_reference_url: "/mock-assets/brands/momo_official.png",
      capture_ms: 1500,
    },
    signals: {
      layer1_lexical: {
        registered_domain: "namkiet.github.io",
        is_allowlisted: false,
        matched_brand_lexical: null,
        typosquat_similarity: 0.4,
        homograph_detected: false,
        suspicious_keywords: ["biometric"],
        suspicious_tld: false,
        baseline_score: 0.45,
        baseline_verdict: "BENIGN",
      },
      layer2_visual: {
        detected_brand: "Vietcombank / MoMo Partner",
        visual_similarity: 0.9,
        brand_domain_mismatch: true,
        matched_reference: "reference_brands/vcb/logo.png",
        logo_bbox: {
          x: 0.05,
          y: 0.06,
          w: 0.1,
          h: 0.08,
          label: "BRAND MISMATCH",
          confidence: 0.9,
        },
        visual_latency_ms: 210,
      },
      layer3_intention: {
        has_credential_form: true,
        sensitive_fields: ["phone", "cccd", "password"],
        external_form_action: true,
        urgency_cues: ["Cập nhật sinh trắc học"],
        intention_score: 0.93,
        form_bbox: {
          x: 0.55,
          y: 0.18,
          w: 0.37,
          h: 0.8,
          label: "CREDENTIAL FORM",
          confidence: 0.93,
        },
        biometric_bbox: {
          x: 0.23,
          y: 0.62,
          w: 0.14,
          h: 0.24,
          label: "BIOMETRIC CAMERA",
          confidence: 0.91,
        },
      },
    },
    decision: {
      verdict: "IMPOSTOR_SUSPECTED",
      risk_score: 94.5,
      calibrated_prob: 0.945,
      confidence: 0.945,
      abstain_reason: null,
      triggered_rules: ["MULTI_BRAND_IMPERSONATION"],
    },
    evidence_summary: {
      summary_vi: "Giả mạo sinh trắc học ngân hàng đối tác.",
      evidence_bullets: ["Yêu cầu quét khuôn mặt và mật khẩu."],
      recommended_action: "Xác nhận giả mạo.",
      sha256_hash: "abc123",
      prompt_injection_detected: false,
    },
    review: {
      status: "CONFIRMED_IMPOSTOR",
      analyst_note: "Xác nhận giả mạo sinh trắc học Vietcombank/MoMo.",
      reviewed_by: "secops-demo@brandshield.local",
      reviewed_at: "2026-12-02T12:10:00+07:00",
    },
  };

  const markedBenignCase6 = {
    ...confirmedCase4,
    case_id: "case_demo_006",
    input_url:
      "https://namkiet.github.io/brandshield-intelligence/case-6-news-hard-negative/",
    signals: {
      ...confirmedCase4.signals,
      layer3_intention: {
        has_credential_form: false,
        sensitive_fields: [],
        external_form_action: false,
        urgency_cues: [],
        intention_score: 0.08,
        form_bbox: null,
        biometric_bbox: null,
      },
    },
    decision: {
      verdict: "BENIGN",
      risk_score: 12.0,
      calibrated_prob: 0.12,
      confidence: 0.88,
      abstain_reason: null,
      triggered_rules: ["ARTICLE_CONTENT_NO_CREDENTIAL_FORM"],
    },
    review: {
      status: "MARKED_BENIGN",
      analyst_note: "Bài báo hợp pháp nhắc tới MoMo, không thu thập dữ liệu nhạy cảm.",
      reviewed_by: "secops-lead@brandshield.local",
      reviewed_at: "2026-12-02T12:12:00+07:00",
    },
  };

  const payload4 = evidencePack.buildEvidencePackPayload(confirmedCase4);
  assert.equal(payload4.human_review.reviewed_by, "secops-demo@brandshield.local");
  assert.equal(
    payload4.human_review.analyst_note,
    "Xác nhận giả mạo sinh trắc học Vietcombank/MoMo."
  );
  assert.equal(
    payload4.signals.layer3_intention.biometric_bbox.label,
    "BIOMETRIC CAMERA"
  );

  const payload6 = evidencePack.buildEvidencePackPayload(markedBenignCase6);
  assert.equal(payload6.human_review.reviewed_by, "secops-lead@brandshield.local");
  assert.equal(
    payload6.human_review.analyst_note,
    "Bài báo hợp pháp nhắc tới MoMo, không thu thập dữ liệu nhạy cảm."
  );

  await evidencePack.downloadEvidencePdf(confirmedCase4);
  await evidencePack.downloadEvidencePdf(markedBenignCase6);

  assert.equal(capturedPdfs.length, 2);
  const pdf4Json = JSON.stringify(capturedPdfs[0].docDefinition);
  const pdf6Json = JSON.stringify(capturedPdfs[1].docDefinition);

  assert.equal(capturedPdfs[0].filename, "Evidence_Pack_case_demo_004.pdf");
  assert.ok(pdf4Json.includes("secops-demo@brandshield.local"));
  assert.ok(pdf4Json.includes("Xác nhận giả mạo sinh trắc học Vietcombank/MoMo."));
  assert.ok(pdf4Json.includes("CONFIRMED_IMPOSTOR"));
  assert.ok(drawnLabels.includes("BIOMETRIC CAMERA 91%"));

  assert.equal(capturedPdfs[1].filename, "Evidence_Pack_case_demo_006.pdf");
  assert.ok(pdf6Json.includes("secops-lead@brandshield.local"));
  assert.ok(
    pdf6Json.includes("Bài báo hợp pháp nhắc tới MoMo, không thu thập dữ liệu nhạy cảm.")
  );
  assert.ok(pdf6Json.includes("MARKED_BENIGN"));
});
