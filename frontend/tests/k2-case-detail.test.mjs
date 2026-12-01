import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const frontendDir = path.resolve(import.meta.dirname, "..");
const repoRoot = path.resolve(frontendDir, "..");

function readFrontend(relPath) {
  return fs.readFileSync(path.join(frontendDir, relPath), "utf8");
}

function assertPngFile(publicRelPath) {
  const fullPath = path.join(frontendDir, "public", publicRelPath.replace(/^\//, ""));
  assert.ok(fs.existsSync(fullPath), `Missing mock asset file: ${fullPath}`);
  const buf = fs.readFileSync(fullPath);
  assert.ok(buf.length > 1000, `Mock asset appears empty: ${fullPath}`);
  // PNG magic bytes: 89 50 4E 47 0D 0A 1A 0A
  assert.equal(buf[0], 0x89, `Not a PNG: ${fullPath}`);
  assert.equal(buf[1], 0x50, `Not a PNG: ${fullPath}`);
  assert.equal(buf[2], 0x4e, `Not a PNG: ${fullPath}`);
  assert.equal(buf[3], 0x47, `Not a PNG: ${fullPath}`);
}

test("All /mock-assets/* files referenced in api_contract.json exist as valid PNGs", () => {
  const contract = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "shared", "api_contract.json"), "utf8")
  );
  const assetPaths = new Set();
  for (const c of contract.mock_data.cases) {
    if (c.capture.screenshot_url?.startsWith("/mock-assets/")) {
      assetPaths.add(c.capture.screenshot_url);
    }
    if (c.capture.official_reference_url?.startsWith("/mock-assets/")) {
      assetPaths.add(c.capture.official_reference_url);
    }
  }
  assert.ok(assetPaths.size >= 5, "Expected at least 5 mock assets in contract");
  for (const rel of assetPaths) {
    assertPngFile(rel);
  }
});

test("All normalized bounding boxes in api_contract.json lie strictly in [0, 1]", () => {
  const contract = JSON.parse(
    fs.readFileSync(path.join(repoRoot, "shared", "api_contract.json"), "utf8")
  );
  for (const c of contract.mock_data.cases) {
    for (const bbox of [
      c.signals.layer2_visual.logo_bbox,
      c.signals.layer3_intention.form_bbox,
      c.signals.layer3_intention.biometric_bbox,
    ]) {
      if (!bbox) continue;
      assert.ok(bbox.x >= 0 && bbox.x <= 1, `Invalid bbox.x in ${c.case_id}`);
      assert.ok(bbox.y >= 0 && bbox.y <= 1, `Invalid bbox.y in ${c.case_id}`);
      assert.ok(bbox.w >= 0 && bbox.x + bbox.w <= 1, `Invalid bbox.w in ${c.case_id}`);
      assert.ok(bbox.h >= 0 && bbox.y + bbox.h <= 1, `Invalid bbox.h in ${c.case_id}`);
      assert.ok(bbox.confidence >= 0 && bbox.confidence <= 1, `Invalid confidence in ${c.case_id}`);
    }
  }
});

test("K2.2 Case 4 mock carries a biometric bbox and the viewer binds it", () => {
  const mockSrc = readFrontend("src/lib/mock-data.ts");
  const viewerSrc = readFrontend("src/components/cases/visual-evidence-viewer.tsx");

  assert.match(mockSrc, /biometric_bbox/);
  assert.match(mockSrc, /BIOMETRIC CAMERA/);
  assert.match(mockSrc, /biometric_bbox: preset\.biometric_bbox \?\? null/);
  assert.match(mockSrc, /screenshot_url: preset\.screenshot_url \?\?/);
  assert.match(mockSrc, /logo_bbox: preset\.logo_bbox \?\?/);
  assert.match(mockSrc, /form_bbox:\s*preset\.form_bbox \?\?/);
  assert.match(mockSrc, /case_004\.png/);
  assertPngFile("/mock-assets/screenshots/case_004.png");

  assert.match(viewerSrc, /activeBiometric/);
  assert.match(viewerSrc, /biometricBbox=\{l3\.biometric_bbox\}/);
  assert.match(viewerSrc, /clampedBiometric/);
});

test("K2.1 Case Detail components exist and enforce positioning & missing-case rules", () => {
  const pageSrc = readFrontend("src/app/cases/[id]/page.tsx");
  const viewerSrc = readFrontend("src/components/cases/visual-evidence-viewer.tsx");
  const breakdownSrc = readFrontend("src/components/cases/ai-tier-breakdown.tsx");
  const apiSrc = readFrontend("src/lib/api.ts");
  const utilsSrc = readFrontend("src/lib/utils.ts");

  assert.match(apiSrc, /resolveArtifactUrl/);
  assert.match(utilsSrc, /clampNormalizedBbox/);
  assert.match(utilsSrc, /inspectUrlSanitization/);
  assert.match(utilsSrc, /getOfficialReferenceFallback/);

  // Must not silently fall back to cases[0]
  assert.doesNotMatch(pageSrc, /\?\?\s*cases\[0\]/);
  assert.match(pageSrc, /Không tìm thấy hồ sơ/);

  // Legal-safe BENIGN & MARKED_BENIGN labels
  assert.match(pageSrc, /Chưa phát hiện dấu hiệu giả mạo thương hiệu/);
  assert.match(pageSrc, /Không phải mạo danh/);

  // Side-by-Side SVG + percentage normalized overlay & 3-tier progress bars
  assert.match(viewerSrc, /aspect-video/);
  assert.match(viewerSrc, /viewBox="0 0 100 100"/);
  assert.match(viewerSrc, /pushLabelBelow/);
  assert.match(breakdownSrc, /role="progressbar"/);
  assert.match(breakdownSrc, /Tầng 1/);
  assert.match(breakdownSrc, /Tầng 2/);
  assert.match(breakdownSrc, /Tầng 3/);
  assert.match(breakdownSrc, /High-Risk Financial Form/);
});
