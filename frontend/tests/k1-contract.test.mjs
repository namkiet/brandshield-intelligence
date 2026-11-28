import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const frontendDir = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(frontendDir, "..");

function readFrontend(relPath) {
  return fs.readFileSync(path.join(frontendDir, relPath), "utf8");
}

test("shared/api_contract.json is synced to frontend/src/data/api_contract.json", () => {
  const shared = fs.readFileSync(
    path.join(repoRoot, "shared", "api_contract.json"),
    "utf8"
  );
  const local = readFrontend("src/data/api_contract.json");
  assert.equal(local, shared);

  const parsed = JSON.parse(local);
  assert.deepEqual(parsed.conventions.sources, [
    "QUICK_CHECK",
    "CT_LOGS",
    "CSKH_REPORT",
    "QR_GATEWAY",
    "THREAT_INTEL",
  ]);
  assert.equal(parsed.mock_data.quick_sample_pills.length, 8);
});

test("BENIGN and MARKED_BENIGN labels comply with MoMo positioning rules", () => {
  const badgeSrc = readFrontend("src/components/shared/verdict-badge.tsx");
  const mockSrc = readFrontend("src/lib/mock-data.ts");

  assert.doesNotMatch(badgeSrc, /"An toàn"/);
  assert.match(badgeSrc, /Chưa phát hiện dấu hiệu giả mạo thương hiệu/);
  assert.match(badgeSrc, /Không phải mạo danh/);

  assert.doesNotMatch(mockSrc, /"Trang an toàn\."/);
  assert.doesNotMatch(mockSrc, /đánh dấu An toàn/);
  assert.match(mockSrc, /Chưa phát hiện dấu hiệu giả mạo thương hiệu/);
});

test("Navigation prioritizes SecOps Triage (/cases) before On-Demand Scan (/)", () => {
  const navSrc = readFrontend("src/components/layout/navbar.tsx");
  const casesIdx = navSrc.indexOf('href: "/cases"');
  const homeIdx = navSrc.indexOf('href: "/"');

  assert.ok(casesIdx !== -1 && homeIdx !== -1, "Both /cases and / nav links must exist");
  assert.ok(casesIdx < homeIdx, "/cases must appear before / in navbar");
  assert.match(navSrc, /On-Demand Scan/);
});

test("All K1.1 app routes exist", () => {
  for (const routeFile of [
    "src/app/page.tsx",
    "src/app/cases/page.tsx",
    "src/app/cases/[id]/page.tsx",
    "src/app/benchmark/page.tsx",
  ]) {
    assert.ok(
      fs.existsSync(path.join(frontendDir, routeFile)),
      `Missing route file: ${routeFile}`
    );
  }
});
