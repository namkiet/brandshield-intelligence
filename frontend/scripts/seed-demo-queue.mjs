#!/usr/bin/env node
/**
 * Idempotent seeding & verification script for the live BrandShield /cases queue.
 * Zero external dependencies (Node 22+ ESM).
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

export const DEFAULT_API_URL = "https://namkiett-brandshield-backend.hf.space";
export const DEFAULT_REVIEWED_BY = "secops-demo@brandshield.local";
export const SCAN_DELAY_MS = 7500;

const DEFAULT_CONTRACT_PATH = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "../../shared/api_contract.json"
);

export const SCENARIO_SOURCE_MAP = {
  mock_1: "CSKH_REPORT",
  mock_2: "CT_LOGS",
  mock_3: "CSKH_REPORT",
  mock_4: "QR_GATEWAY",
  mock_5: "THREAT_INTEL",
  mock_6: "THREAT_INTEL",
  mock_7: "QR_GATEWAY",
  mock_8: "QUICK_CHECK",
};

const HITL_REVIEW_TARGETS = [
  {
    status: "CONFIRMED_IMPOSTOR",
    minCount: 2,
    preferredScenarios: ["mock_4", "mock_5", "mock_1", "mock_3", "mock_2"],
    notesByScenario: {
      mock_4:
        "Xác nhận giả mạo trang cập nhật sinh trắc học ngân hàng đối tác để đánh cắp mật khẩu, CCCD và dữ liệu khuôn mặt.",
      mock_5:
        "Xác nhận giả mạo trang khóa ví MoMo thu thập SĐT + PIN 6 số; đã vô hiệu hóa chuỗi Prompt Injection ẩn trong DOM.",
      mock_1:
        "Xác nhận giả mạo thương hiệu MoMo kèm biểu mẫu thu thập số điện thoại và mã OTP 6 số trên tên miền ngoài Allowlist.",
      mock_3:
        "Xác nhận giả mạo thông báo nâng hạn mức Ví Trả Sau kèm đồng hồ đếm ngược ép nhập CCCD và mã PIN.",
      mock_2:
        "Xác nhận tên miền typosquatting m0mo-quatang giả mạo logo MoMo thu thập SĐT và OTP.",
    },
  },
  {
    status: "MARKED_BENIGN",
    minCount: 2,
    preferredScenarios: ["mock_6", "mock_7"],
    notesByScenario: {
      mock_6:
        "Bài viết tin tức đề cập thương hiệu MoMo hợp pháp, không có biểu mẫu thu thập OTP/PIN/CCCD; đánh dấu không phải mạo danh để giảm False Takedown.",
      mock_7:
        "Trang cửa hàng gắn huy hiệu chấp nhận thanh toán MoMo hợp lệ, không phát hiện hành vi thu thập thông tin nhạy cảm.",
    },
  },
  {
    status: "FOLLOW_UP",
    minCount: 1,
    preferredScenarios: ["mock_8", "mock_2", "mock_1"],
    notesByScenario: {
      mock_8:
        "Cổng Abstain chuyển duyệt thủ công: trang khuyến mãi có tín hiệu thương hiệu trung bình, cần đối chiếu thêm chiến dịch đối tác.",
      mock_2:
        "Cần theo dõi thêm chuỗi chuyển hướng và hạ tầng tên miền trước khi gửi yêu cầu gỡ bỏ.",
      mock_1:
        "Chuyển theo dõi thêm dấu hiệu hạ tầng và đối chiếu nguồn báo cáo CSKH.",
    },
  },
];

/** Normalize scenario URLs so trailing slashes and trailing index.html match cleanly. */
export function normalizeScenarioUrl(rawUrl) {
  if (!rawUrl || typeof rawUrl !== "string") return "";
  const trimmed = rawUrl.trim();
  if (!trimmed) return "";
  try {
    const parsed = new URL(trimmed);
    const cleanedPath = parsed.pathname
      .replace(/\/index\.html?$/i, "")
      .replace(/\/+$/, "");
    return `${parsed.protocol.toLowerCase()}//${parsed.host.toLowerCase()}${cleanedPath}`;
  } catch {
    return trimmed.replace(/\/index\.html?$/i, "").replace(/\/+$/, "");
  }
}

export function loadScenarioPills(contractPath = DEFAULT_CONTRACT_PATH) {
  const raw = fs.readFileSync(contractPath, "utf8");
  const parsed = JSON.parse(raw);
  const pills = parsed?.mock_data?.quick_sample_pills;
  if (!Array.isArray(pills) || pills.length === 0) {
    throw new Error(`No quick_sample_pills found in ${contractPath}`);
  }
  return pills;
}

function sortCasesNewestFirst(cases) {
  return [...cases].sort((a, b) =>
    String(b?.scanned_at ?? "").localeCompare(String(a?.scanned_at ?? ""))
  );
}

export function mapCasesToScenarios(pills, existingCases) {
  const ordered = sortCasesNewestFirst(existingCases);
  const map = new Map();
  for (const pill of pills) {
    const target = normalizeScenarioUrl(pill.url);
    const matched = ordered.find(
      (item) =>
        normalizeScenarioUrl(item?.input_url) === target ||
        normalizeScenarioUrl(item?.capture?.final_url) === target
    );
    map.set(pill.id, matched ?? null);
  }
  return map;
}

/** Plan which scenarios need POST /api/v1/scan (missing or listed in forceRescanIds). */
export function planMissingScenarios(
  pills,
  existingCases,
  { forceRescanIds = [] } = {}
) {
  const forcedSet = new Set(
    forceRescanIds.map((id) => id.trim()).filter(Boolean)
  );
  const scenarioCases = mapCasesToScenarios(pills, existingCases);
  const plan = [];

  for (const pill of pills) {
    const existing = scenarioCases.get(pill.id);
    const isForced = forcedSet.has(pill.id);
    if (!existing || isForced) {
      plan.push({
        id: pill.id,
        url: pill.url,
        source: SCENARIO_SOURCE_MAP[pill.id] ?? "QUICK_CHECK",
        force_rescan: isForced,
        reason: isForced ? "force-rescan" : "missing",
      });
    }
  }
  return plan;
}

/**
 * Plan idempotent PATCH /review calls so the queue covers CONFIRMED_IMPOSTOR (>=2),
 * MARKED_BENIGN (>=2), and FOLLOW_UP (>=1) while leaving remaining cases PENDING.
 */
export function planHitlReviews(
  pills,
  existingCases,
  { forceReview = false, reviewedBy = DEFAULT_REVIEWED_BY } = {}
) {
  const scenarioCases = mapCasesToScenarios(pills, existingCases);
  const ordered = sortCasesNewestFirst(existingCases);
  const plannedCaseIds = new Set();
  const plan = [];

  for (const target of HITL_REVIEW_TARGETS) {
    const existingInStatus = forceReview
      ? 0
      : ordered.filter((c) => c?.review?.status === target.status).length;
    let covered = existingInStatus;

    for (const scenarioId of target.preferredScenarios) {
      if (covered >= target.minCount) break;
      const item = scenarioCases.get(scenarioId);
      if (!item || plannedCaseIds.has(item.case_id)) continue;

      const currentStatus = item.review?.status ?? "PENDING";
      if (!forceReview && currentStatus !== "PENDING") continue;

      plannedCaseIds.add(item.case_id);
      plan.push({
        case_id: item.case_id,
        scenario_id: scenarioId,
        status: target.status,
        reviewed_by: reviewedBy,
        analyst_note:
          target.notesByScenario[scenarioId] ??
          `Thẩm định demo SecOps cho ${scenarioId} (${target.status}).`,
      });
      covered += 1;
    }
  }

  return plan;
}

export function summarizeQueueState(pills, cases) {
  const scenarioMap = mapCasesToScenarios(pills, cases);
  const reviewCounts = {
    PENDING: 0,
    CONFIRMED_IMPOSTOR: 0,
    MARKED_BENIGN: 0,
    FOLLOW_UP: 0,
  };
  const reviewedCases = [];

  for (const item of cases) {
    const st = item?.review?.status ?? "PENDING";
    reviewCounts[st] = (reviewCounts[st] ?? 0) + 1;
    if (st !== "PENDING") {
      reviewedCases.push({
        case_id: item.case_id,
        status: st,
        reviewed_by: item.review?.reviewed_by ?? null,
        analyst_note: item.review?.analyst_note ?? "",
      });
    }
  }

  const scenarios = pills.map((pill) => {
    const item = scenarioMap.get(pill.id);
    return {
      id: pill.id,
      url: pill.url,
      case_id: item?.case_id ?? null,
      verdict: item?.decision?.verdict ?? null,
      detected_brand: item?.signals?.layer2_visual?.detected_brand ?? null,
      review_status: item?.review?.status ?? null,
      biometric_bbox: item?.signals?.layer3_intention?.biometric_bbox ?? null,
    };
  });

  return {
    totalCases: cases.length,
    scenarios,
    reviewCounts,
    reviewedCases,
  };
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchJsonWithRetry(url, options = {}, { maxRetries = 3 } = {}) {
  let attempt = 0;
  while (true) {
    const res = await fetch(url, options);
    if (res.ok) {
      return res.json();
    }
    const retryable = res.status === 429 || res.status === 503;
    if (!retryable || attempt >= maxRetries) {
      const body = await res.text().catch(() => "");
      throw new Error(`HTTP ${res.status} on ${url}: ${body.slice(0, 300)}`);
    }
    const retryAfterSec = Number(res.headers.get("retry-after") || "0");
    const waitMs =
      retryAfterSec > 0 ? retryAfterSec * 1000 : 12000 * (attempt + 1);
    console.warn(
      `[retry] HTTP ${res.status} on ${url}; waiting ${Math.round(waitMs / 1000)}s...`
    );
    attempt += 1;
    await sleep(waitMs);
  }
}

export function parseArgs(argv) {
  const args = {
    apiUrl: process.env.BRANDSHIELD_API_URL || DEFAULT_API_URL,
    dryRun: false,
    forceRescan: [],
    forceReview: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const token = argv[i];
    if (token === "--dry-run") {
      args.dryRun = true;
    } else if (token === "--force-review") {
      args.forceReview = true;
    } else if (token === "--api-url" && argv[i + 1]) {
      args.apiUrl = argv[++i].replace(/\/+$/, "");
    } else if (token === "--force-rescan" && argv[i + 1]) {
      args.forceRescan = argv[++i]
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
    }
  }
  return args;
}

export async function main(argv = process.argv.slice(2)) {
  const args = parseArgs(argv);
  const pills = loadScenarioPills();

  console.log(`Target API: ${args.apiUrl}`);
  const initialRes = await fetchJsonWithRetry(`${args.apiUrl}/api/v1/cases?limit=100`);
  const initialCases = initialRes.items ?? [];
  console.log(`Fetched ${initialCases.length} existing cases (total=${initialRes.total}).`);

  const scanPlan = planMissingScenarios(pills, initialCases, {
    forceRescanIds: args.forceRescan,
  });
  console.log(`Planned scans (${scanPlan.length}):`);
  for (const item of scanPlan) {
    console.log(`  - ${item.id} (${item.reason}) [${item.source}] ${item.url}`);
  }

  let currentCases = initialCases;
  if (!args.dryRun && scanPlan.length > 0) {
    for (let i = 0; i < scanPlan.length; i += 1) {
      const step = scanPlan[i];
      if (i > 0) {
        console.log(`Waiting ${SCAN_DELAY_MS / 1000}s to respect scan rate limit...`);
        await sleep(SCAN_DELAY_MS);
      }
      console.log(`Scanning ${step.id} (${step.url})...`);
      const scanned = await fetchJsonWithRetry(`${args.apiUrl}/api/v1/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: step.url,
          source: step.source,
          force_rescan: step.force_rescan,
        }),
      });
      console.log(
        `  -> ${scanned.case_id} | verdict=${scanned.decision?.verdict} | brand=${scanned.signals?.layer2_visual?.detected_brand}`
      );
    }
    const refreshed = await fetchJsonWithRetry(`${args.apiUrl}/api/v1/cases?limit=100`);
    currentCases = refreshed.items ?? [];
  }

  const reviewPlan = planHitlReviews(pills, currentCases, {
    forceReview: args.forceReview,
  });
  console.log(`Planned HITL reviews (${reviewPlan.length}):`);
  for (const rev of reviewPlan) {
    console.log(
      `  - ${rev.case_id} (${rev.scenario_id}) -> ${rev.status} by ${rev.reviewed_by}`
    );
  }

  if (!args.dryRun && reviewPlan.length > 0) {
    for (const rev of reviewPlan) {
      await fetchJsonWithRetry(
        `${args.apiUrl}/api/v1/cases/${encodeURIComponent(rev.case_id)}/review`,
        {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            status: rev.status,
            analyst_note: rev.analyst_note,
            reviewed_by: rev.reviewed_by,
          }),
        }
      );
    }
  }

  const finalRes = args.dryRun
    ? { items: currentCases }
    : await fetchJsonWithRetry(`${args.apiUrl}/api/v1/cases?limit=100`);
  const summary = summarizeQueueState(pills, finalRes.items ?? []);

  console.log("\n=== Scenario Coverage (mock_1 - mock_8) ===");
  for (const s of summary.scenarios) {
    console.log(
      `${s.id} | ${s.case_id ?? "MISSING"} | verdict=${s.verdict ?? "—"} | brand=${s.detected_brand ?? "null"} | review=${s.review_status ?? "—"}`
    );
  }

  const case4 = summary.scenarios.find((s) => s.id === "mock_4");
  console.log(
    `\nCa 4 biometric_bbox: ${case4?.biometric_bbox ? JSON.stringify(case4.biometric_bbox) : "NULL/MISSING"}`
  );
  console.log("HITL State Counts:", JSON.stringify(summary.reviewCounts));
  console.log("Reviewed Cases:");
  for (const rc of summary.reviewedCases) {
    console.log(
      `  - ${rc.case_id} | ${rc.status} | ${rc.reviewed_by} | ${rc.analyst_note}`
    );
  }

  if (!args.dryRun) {
    const missing = summary.scenarios.filter((s) => !s.case_id);
    if (missing.length > 0) {
      throw new Error(
        `Missing scenarios after seeding: ${missing.map((m) => m.id).join(", ")}`
      );
    }
    if (!case4?.biometric_bbox) {
      throw new Error("Ca 4 (mock_4) is missing signals.layer3_intention.biometric_bbox");
    }
  }
}

const isDirectRun =
  process.argv[1] &&
  path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));
if (isDirectRun) {
  main().catch((err) => {
    console.error(err);
    process.exitCode = 1;
  });
}
