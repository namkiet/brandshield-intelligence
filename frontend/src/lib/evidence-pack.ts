import { getApiAuthHeaders, resolveArtifactUrl } from "@/lib/api";
import type { BoundingBox, ScanResult } from "@/lib/types";
import {
  clampNormalizedBbox,
  defangUrl,
  formatTimeUtc7,
  getDisplayUrl,
} from "@/lib/utils";

function getVerdictDisplayVi(verdict: ScanResult["decision"]["verdict"]): string {
  if (verdict === "IMPOSTOR_SUSPECTED") {
    return "Nghi ngờ giả mạo thương hiệu (IMPOSTOR_SUSPECTED)";
  }
  if (verdict === "ABSTAIN_NEEDS_REVIEW") {
    return "Cần chuyên viên xác minh (ABSTAIN_NEEDS_REVIEW)";
  }
  return "Chưa phát hiện dấu hiệu giả mạo thương hiệu (BENIGN)";
}

function getReviewStatusDisplayVi(
  status: ScanResult["review"]["status"]
): string {
  if (status === "CONFIRMED_IMPOSTOR") return "Đã xác nhận giả mạo (CONFIRMED_IMPOSTOR)";
  if (status === "MARKED_BENIGN") return "Không phải mạo danh (MARKED_BENIGN)";
  if (status === "FOLLOW_UP") return "Theo dõi thêm (FOLLOW_UP)";
  return "Chờ duyệt (PENDING)";
}

export function buildEvidencePackPayload(item: ScanResult) {
  const displayInput = getDisplayUrl(item.input_url);
  const displayFinal = item.capture.final_url
    ? getDisplayUrl(item.capture.final_url)
    : null;
  const isSimulation =
    item.input_url.includes("github.io") ||
    (item.capture.final_url ?? "").includes("github.io");

  return {
    schema_version: "1.0.0",
    report_type: "DEFENSIVE_EVIDENCE_REPORT",
    data_classification: isSimulation
      ? "SIMULATION_ONLY"
      : "INTERNAL_SECOPS_EVIDENCE",
    exported_at: formatTimeUtc7(new Date().toISOString()),
    integrity: {
      sha256_hash: item.evidence_summary.sha256_hash,
      verification_note:
        "Canonical SHA-256 computed by BrandShield Backend over final_url, scanned_at, screenshot_sha256, and canonical signals.",
    },
    case_identity: {
      case_id: item.case_id,
      scanned_at: item.scanned_at,
      scanned_at_utc7: formatTimeUtc7(item.scanned_at),
      source: item.source,
      input_url_defanged: defangUrl(displayInput),
      final_url_defanged: displayFinal ? defangUrl(displayFinal) : null,
    },
    capture: item.capture,
    signals: item.signals,
    decision: {
      ...item.decision,
      verdict_display_vi: getVerdictDisplayVi(item.decision.verdict),
    },
    evidence_summary: item.evidence_summary,
    human_review: {
      ...item.review,
      status_display_vi: getReviewStatusDisplayVi(item.review.status),
      reviewed_at_utc7: formatTimeUtc7(item.review.reviewed_at),
    },
    disclosure: {
      rdap_lookup: "NOT_COLLECTED",
      auto_takedown: false,
      disclaimer:
        "Các chỉ số AI là bằng chứng suy diễn (DERIVED) hỗ trợ chuyên viên SecOps. Báo cáo không cấu thành kết luận pháp lý và không tự động gửi yêu cầu gỡ bỏ ra bên ngoài.",
    },
  };
}

function triggerDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function downloadEvidenceJson(item: ScanResult): void {
  const payload = buildEvidencePackPayload(item);
  const blob = new Blob([JSON.stringify(payload, null, 2)], {
    type: "application/json;charset=utf-8",
  });
  triggerDownload(blob, `Evidence_Pack_${item.case_id}.json`);
}

let cachedFontVfs: Record<string, string> | null = null;

function arrayBufferToBase64(buffer: ArrayBuffer): string {
  const bytes = new Uint8Array(buffer);
  const chunkSize = 0x8000;
  let binary = "";
  for (let i = 0; i < bytes.length; i += chunkSize) {
    binary += String.fromCharCode(...bytes.subarray(i, i + chunkSize));
  }
  return btoa(binary);
}

async function loadVietnameseFonts(): Promise<Record<string, string>> {
  if (cachedFontVfs) return cachedFontVfs;
  const [regRes, boldRes] = await Promise.all([
    fetch("/fonts/bs-regular.ttf"),
    fetch("/fonts/bs-bold.ttf"),
  ]);
  if (!regRes.ok || !boldRes.ok) {
    throw new Error("Không thể tải font tiếng Việt để xuất PDF.");
  }
  const [regBuf, boldBuf] = await Promise.all([
    regRes.arrayBuffer(),
    boldRes.arrayBuffer(),
  ]);
  cachedFontVfs = {
    "bs-regular.ttf": arrayBufferToBase64(regBuf),
    "bs-bold.ttf": arrayBufferToBase64(boldBuf),
  };
  return cachedFontVfs;
}

function drawBoxOnCanvas(
  ctx: CanvasRenderingContext2D,
  width: number,
  height: number,
  bbox: BoundingBox,
  strokeColor: string,
  fillColor: string
) {
  const c = clampNormalizedBbox(bbox);
  const rx = c.x * width;
  const ry = c.y * height;
  const rw = c.w * width;
  const rh = c.h * height;

  ctx.fillStyle = fillColor;
  ctx.fillRect(rx, ry, rw, rh);
  ctx.lineWidth = 3;
  ctx.strokeStyle = strokeColor;
  ctx.strokeRect(rx, ry, rw, rh);

  const label = `${bbox.label} ${Math.round(bbox.confidence * 100)}%`;
  ctx.font = "bold 14px sans-serif";
  const textW = ctx.measureText(label).width + 12;
  const labelY = c.pushLabelBelow ? Math.min(height - 22, ry + rh + 4) : Math.max(4, ry - 22);
  ctx.fillStyle = strokeColor;
  ctx.fillRect(rx, labelY, textW, 20);
  ctx.fillStyle = "#ffffff";
  ctx.fillText(label, rx + 6, labelY + 15);
}

export async function renderScreenshotWithBboxes(
  item: ScanResult
): Promise<string | null> {
  const src = resolveArtifactUrl(item.capture.screenshot_url);
  if (!src || item.capture.status !== "OK") return null;

  try {
    const authHeaders =
      typeof getApiAuthHeaders === "function" ? getApiAuthHeaders() : {};
    const fetchInit: RequestInit =
      Object.keys(authHeaders).length > 0 && src.includes("/api/v1/")
        ? { mode: "cors", headers: authHeaders }
        : { mode: "cors" };
    const res = await fetch(src, fetchInit);
    if (!res.ok) return null;
    const blob = await res.blob();
    const imgUrl = URL.createObjectURL(blob);

    try {
      const img = await new Promise<HTMLImageElement>((resolve, reject) => {
        const el = new Image();
        el.onload = () => resolve(el);
        el.onerror = () => reject(new Error("Image decode failed"));
        el.src = imgUrl;
      });

      const canvas = document.createElement("canvas");
      canvas.width = img.naturalWidth || 1280;
      canvas.height = img.naturalHeight || 720;
      const ctx = canvas.getContext("2d");
      if (!ctx) return null;

      ctx.drawImage(img, 0, 0, canvas.width, canvas.height);

      const { logo_bbox } = item.signals.layer2_visual;
      const { form_bbox, biometric_bbox } = item.signals.layer3_intention;
      if (logo_bbox) {
        const isBenign =
          item.decision.verdict === "BENIGN" ||
          logo_bbox.label.toUpperCase().includes("REFERENCE");
        const isMismatch =
          item.signals.layer2_visual.brand_domain_mismatch &&
          item.decision.verdict !== "ABSTAIN_NEEDS_REVIEW";
        drawBoxOnCanvas(
          ctx,
          canvas.width,
          canvas.height,
          logo_bbox,
          isBenign ? "#10b981" : isMismatch ? "#ef4444" : "#f59e0b",
          isBenign
            ? "rgba(16,185,129,0.14)"
            : isMismatch
            ? "rgba(239,68,68,0.14)"
            : "rgba(245,158,11,0.14)"
        );
      }
      if (form_bbox) {
        drawBoxOnCanvas(
          ctx,
          canvas.width,
          canvas.height,
          form_bbox,
          "#f59e0b",
          "rgba(245,158,11,0.14)"
        );
      }
      if (biometric_bbox) {
        drawBoxOnCanvas(
          ctx,
          canvas.width,
          canvas.height,
          {
            ...biometric_bbox,
            label: biometric_bbox.label || "BIOMETRIC CAMERA",
          },
          "#e11d48",
          "rgba(225,29,72,0.14)"
        );
      }
      return canvas.toDataURL("image/png");
    } finally {
      URL.revokeObjectURL(imgUrl);
    }
  } catch {
    return null;
  }
}

export async function downloadEvidencePdf(item: ScanResult): Promise<void> {
  const [{ default: pdfMake }, vfs, screenshotDataUrl] = await Promise.all([
    import("pdfmake/build/pdfmake"),
    loadVietnameseFonts(),
    renderScreenshotWithBboxes(item),
  ]);

  const pdfMakeAny = pdfMake as unknown as {
    addVirtualFileSystem: (vfs: Record<string, string>) => void;
    addFonts: (
      fonts: Record<
        string,
        { normal: string; bold: string; italics: string; bolditalics: string }
      >
    ) => void;
    createPdf: (docDefinition: unknown) => {
      download: (filename: string) => void;
    };
  };

  pdfMakeAny.addVirtualFileSystem(vfs);
  pdfMakeAny.addFonts({
    BrandFont: {
      normal: "bs-regular.ttf",
      bold: "bs-bold.ttf",
      italics: "bs-regular.ttf",
      bolditalics: "bs-bold.ttf",
    },
  });

  const payload = buildEvidencePackPayload(item);
  const { layer1_lexical: l1, layer2_visual: l2, layer3_intention: l3 } =
    item.signals;

  const content: unknown[] = [
    {
      text: "BRANDSHIELD INTELLIGENCE — DEFENSIVE EVIDENCE REPORT",
      style: "bannerTitle",
    },
    {
      text: `Phân loại: ${payload.data_classification} · Xuất lúc ${payload.exported_at}`,
      style: "bannerSub",
      margin: [0, 2, 0, 10],
    },
    { text: "1. THÔNG TIN ĐỊNH DANH HỒ SƠ", style: "sectionTitle" },
    {
      table: {
        widths: [140, "*"],
        body: [
          ["Case ID", item.case_id],
          ["Thời điểm quét (UTC+7)", payload.case_identity.scanned_at_utc7],
          ["Nguồn tiếp nhận", item.source],
          ["URL gốc (defanged)", payload.case_identity.input_url_defanged],
          ["SHA-256 toàn vẹn", item.evidence_summary.sha256_hash],
        ],
      },
      layout: "lightHorizontalLines",
      margin: [0, 4, 0, 10],
    },
    { text: "2. QUAN SÁT KỸ THUẬT SANDBOX", style: "sectionTitle" },
    {
      ul: [
        `Trạng thái chụp: ${item.capture.status} · HTTP ${item.capture.http_status ?? "—"} · ${item.capture.capture_ms} ms`,
        `URL đích cuối: ${payload.case_identity.final_url_defanged ?? "—"}`,
        `Chứng chỉ TLS: ${item.capture.tls_valid ? "Hợp lệ" : "Không hợp lệ"} (${item.capture.tls_issuer ?? "Không có CA"})`,
        `Chuỗi chuyển hướng: ${item.capture.redirect_chain.length} bước`,
      ],
      margin: [0, 4, 0, 6],
    },
  ];

  if (screenshotDataUrl) {
    content.push({
      image: screenshotDataUrl,
      width: 500,
      margin: [0, 2, 0, 10],
    });
  } else {
    content.push({
      text: "[Không có ảnh chụp màn hình Sandbox khả dụng cho hồ sơ này]",
      italics: true,
      color: "#64748b",
      margin: [0, 2, 0, 10],
    });
  }

  content.push(
    { text: "3. PHÂN TÍCH ĐA PHƯƠNG THỨC 3 TẦNG", style: "sectionTitle" },
    {
      ul: [
        `Tầng 1 (Lexical & Allowlist): Domain ${l1.registered_domain ?? "—"} · Allowlist: ${l1.is_allowlisted ? "Có" : "Không"} · Typosquat: ${(l1.typosquat_similarity * 100).toFixed(0)}% · Điểm: ${(l1.baseline_score * 100).toFixed(0)}%`,
        `Tầng 2 (Visual Brand SigLIP 2): Thương hiệu ${l2.detected_brand ?? "Không khớp"} · Độ tương đồng: ${(l2.visual_similarity * 100).toFixed(0)}% · Brand Mismatch: ${l2.brand_domain_mismatch ? "Có" : "Không"} · ${l2.visual_latency_ms} ms`,
        `Tầng 3 (DOM Intention): Credential form: ${l3.has_credential_form ? "Có" : "Không"} · Trường nhạy cảm: ${l3.sensitive_fields.join(", ") || "Không"} · Gửi ngoài domain: ${l3.external_form_action ? "Có" : "Không"} · Điểm: ${(l3.intention_score * 100).toFixed(0)}%`,
      ],
      margin: [0, 4, 0, 10],
    },
    { text: "4. QUYẾT ĐỊNH MÔ HÌNH & TÓM TẮT", style: "sectionTitle" },
    {
      ul: [
        `Kết luận AI: ${payload.decision.verdict_display_vi}`,
        `Risk Score: ${item.decision.risk_score.toFixed(1)} / 100 (Confidence: ${item.decision.confidence.toFixed(3)})`,
        `Luật kích hoạt: ${item.decision.triggered_rules.join(", ") || "—"}`,
        ...(item.decision.abstain_reason
          ? [`Lý do Abstain: ${item.decision.abstain_reason}`]
          : []),
        `Prompt Injection trong DOM: ${item.evidence_summary.prompt_injection_detected ? "Có (đã vô hiệu hóa)" : "Không"}`,
      ],
      margin: [0, 4, 0, 4],
    },
    {
      text: item.evidence_summary.summary_vi,
      bold: true,
      margin: [0, 2, 0, 4],
    },
    {
      ul: [...item.evidence_summary.evidence_bullets],
      margin: [0, 0, 0, 10],
    },
    { text: "5. XÁC MINH CON NGƯỜI (HUMAN-IN-THE-LOOP)", style: "sectionTitle" },
    {
      table: {
        widths: [140, "*"],
        body: [
          ["Trạng thái duyệt SOC", payload.human_review.status_display_vi],
          ["Chuyên viên xác minh", item.review.reviewed_by ?? "Chưa duyệt"],
          ["Thời điểm xác minh", payload.human_review.reviewed_at_utc7],
          ["Ghi chú thẩm định", item.review.analyst_note || "—"],
        ],
      },
      layout: "lightHorizontalLines",
      margin: [0, 4, 0, 10],
    },
    { text: "6. CÔNG KHAI GIỚI HẠN & MIỄN TRỪ", style: "sectionTitle" },
    {
      text: `RDAP/ASN Lookup: ${payload.disclosure.rdap_lookup}. ${payload.disclosure.disclaimer}`,
      fontSize: 9,
      color: "#475569",
      margin: [0, 4, 0, 0],
    }
  );

  const docDefinition = {
    pageSize: "A4",
    pageMargins: [36, 36, 36, 36],
    defaultStyle: {
      font: "BrandFont",
      fontSize: 10,
      lineHeight: 1.3,
    },
    styles: {
      bannerTitle: {
        fontSize: 13,
        bold: true,
        color: "#c2185b",
      },
      bannerSub: {
        fontSize: 9,
        color: "#475569",
      },
      sectionTitle: {
        fontSize: 11,
        bold: true,
        color: "#0f172a",
        margin: [0, 4, 0, 2],
      },
    },
    content,
  };

  pdfMakeAny.createPdf(docDefinition).download(`Evidence_Pack_${item.case_id}.pdf`);
}
