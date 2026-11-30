import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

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

  assert.ok(fs.existsSync(path.join(frontendDir, "public/fonts/bs-regular.ttf")));
  assert.ok(fs.existsSync(path.join(frontendDir, "public/fonts/bs-bold.ttf")));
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
