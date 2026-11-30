"use client";

import { useEffect, useState } from "react";
import {
  CheckCircle2,
  Eye,
  EyeOff,
  GitBranch,
  Globe,
  Lock,
  Maximize2,
  ShieldAlert,
  ShieldCheck,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { resolveArtifactUrl } from "@/lib/api";
import type { BoundingBox, ScanResult } from "@/lib/types";
import {
  clampNormalizedBbox,
  getOfficialReferenceFallback,
} from "@/lib/utils";

type OverlayMode = "all" | "logo" | "form" | "none";

interface BoxStyle {
  stroke: string;
  fill: string;
  tag: string;
}

function getLogoBoxStyle(item: ScanResult, bbox: BoundingBox): BoxStyle {
  if (
    item.decision.verdict === "BENIGN" ||
    bbox.label.toUpperCase().includes("REFERENCE")
  ) {
    return {
      stroke: "#10b981",
      fill: "rgba(16, 185, 129, 0.14)",
      tag: "BRAND REFERENCE",
    };
  }
  if (
    item.signals.layer2_visual.brand_domain_mismatch &&
    item.decision.verdict !== "ABSTAIN_NEEDS_REVIEW"
  ) {
    return {
      stroke: "#ef4444",
      fill: "rgba(239, 68, 68, 0.14)",
      tag: "BRAND MISMATCH",
    };
  }
  return {
    stroke: "#f59e0b",
    fill: "rgba(245, 158, 11, 0.14)",
    tag: bbox.label || "UNCERTAIN BRAND",
  };
}

function NormalizedBboxLayer({
  logoBbox,
  formBbox,
  biometricBbox,
  logoStyle,
  showLogo,
  showForm,
  highlighted,
}: {
  logoBbox: BoundingBox | null;
  formBbox: BoundingBox | null;
  biometricBbox?: BoundingBox | null;
  logoStyle: BoxStyle | null;
  showLogo: boolean;
  showForm: boolean;
  highlighted: "logo" | "form" | null;
}) {
  const activeLogo = showLogo && logoBbox && logoStyle ? logoBbox : null;
  const activeForm = showForm && formBbox ? formBbox : null;
  const activeBiometric = showForm && biometricBbox ? biometricBbox : null;

  if (!activeLogo && !activeForm && !activeBiometric) return null;

  const clampedLogo = activeLogo ? clampNormalizedBbox(activeLogo) : null;
  const clampedForm = activeForm ? clampNormalizedBbox(activeForm) : null;
  const clampedBiometric = activeBiometric ? clampNormalizedBbox(activeBiometric) : null;

  return (
    <>
      <svg
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 h-full w-full"
      >
        {clampedLogo && logoStyle && (
          <rect
            x={clampedLogo.x * 100}
            y={clampedLogo.y * 100}
            width={clampedLogo.w * 100}
            height={clampedLogo.h * 100}
            fill={logoStyle.fill}
            stroke={logoStyle.stroke}
            strokeWidth={highlighted === "logo" ? 3 : 2}
            vectorEffect="non-scaling-stroke"
            rx={0.5}
          />
        )}
        {clampedForm && (
          <rect
            x={clampedForm.x * 100}
            y={clampedForm.y * 100}
            width={clampedForm.w * 100}
            height={clampedForm.h * 100}
            fill="rgba(245, 158, 11, 0.14)"
            stroke="#f59e0b"
            strokeWidth={highlighted === "form" ? 3 : 2}
            vectorEffect="non-scaling-stroke"
            rx={0.5}
          />
        )}
        {clampedBiometric && (
          <rect
            x={clampedBiometric.x * 100}
            y={clampedBiometric.y * 100}
            width={clampedBiometric.w * 100}
            height={clampedBiometric.h * 100}
            fill="rgba(225, 29, 72, 0.14)"
            stroke="#e11d48"
            strokeWidth={2}
            vectorEffect="non-scaling-stroke"
            rx={0.5}
          />
        )}
      </svg>

      {activeLogo && clampedLogo && logoStyle && (
        <div
          style={{
            left: `${clampedLogo.x * 100}%`,
            top: `${clampedLogo.y * 100}%`,
            width: `${clampedLogo.w * 100}%`,
            height: `${clampedLogo.h * 100}%`,
          }}
          className="pointer-events-none absolute"
        >
          <span
            style={{ backgroundColor: logoStyle.stroke }}
            className={`font-mono-tech absolute whitespace-nowrap rounded-[2px] px-1.5 py-0.5 text-[10px] font-semibold text-white shadow-sm ${
              clampedLogo.pushLabelBelow ? "top-full mt-1" : "-top-5"
            } ${clampedLogo.alignRight ? "right-0" : "left-0"}`}
          >
            {activeLogo.label} {Math.round(activeLogo.confidence * 100)}%
          </span>
        </div>
      )}

      {activeForm && clampedForm && (
        <div
          style={{
            left: `${clampedForm.x * 100}%`,
            top: `${clampedForm.y * 100}%`,
            width: `${clampedForm.w * 100}%`,
            height: `${clampedForm.h * 100}%`,
          }}
          className="pointer-events-none absolute"
        >
          <span
            style={{ backgroundColor: "#d97706" }}
            className={`font-mono-tech absolute whitespace-nowrap rounded-[2px] px-1.5 py-0.5 text-[10px] font-semibold text-white shadow-sm ${
              clampedForm.pushLabelBelow ? "top-full mt-1" : "-top-5"
            } ${clampedForm.alignRight ? "right-0" : "left-0"}`}
          >
            {activeForm.label} {Math.round(activeForm.confidence * 100)}%
          </span>
        </div>
      )}

      {activeBiometric && clampedBiometric && (
        <div
          style={{
            left: `${clampedBiometric.x * 100}%`,
            top: `${clampedBiometric.y * 100}%`,
            width: `${clampedBiometric.w * 100}%`,
            height: `${clampedBiometric.h * 100}%`,
          }}
          className="pointer-events-none absolute"
        >
          <span
            style={{ backgroundColor: "#e11d48" }}
            className={`font-mono-tech absolute whitespace-nowrap rounded-[2px] px-1.5 py-0.5 text-[10px] font-semibold text-white shadow-sm ${
              clampedBiometric.pushLabelBelow ? "top-full mt-1" : "-top-5"
            } ${clampedBiometric.alignRight ? "right-0" : "left-0"}`}
          >
            {activeBiometric.label || "BIOMETRIC CAMERA"} {Math.round(activeBiometric.confidence * 100)}%
          </span>
        </div>
      )}
    </>
  );
}

export function VisualEvidenceViewer({
  item,
  middleSlot,
}: {
  item: ScanResult;
  middleSlot?: React.ReactNode;
}) {
  const [overlayMode, setOverlayMode] = useState<OverlayMode>("all");
  const [suspectImgError, setSuspectImgError] = useState(false);
  const [officialImgError, setOfficialImgError] = useState(false);
  const [zoomTarget, setZoomTarget] = useState<"suspect" | "official" | null>(
    null
  );

  useEffect(() => {
    if (!zoomTarget) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setZoomTarget(null);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [zoomTarget]);

  const { capture, signals } = item;
  const { layer1_lexical: l1, layer2_visual: l2, layer3_intention: l3 } = signals;

  const screenshotSrc = resolveArtifactUrl(capture.screenshot_url);
  const officialRef = getOfficialReferenceFallback(
    l2.detected_brand,
    capture.official_reference_url
  );
  const officialSrc = resolveArtifactUrl(officialRef.url);

  const logoStyle = l2.logo_bbox ? getLogoBoxStyle(item, l2.logo_bbox) : null;
  const showLogo = overlayMode === "all" || overlayMode === "logo";
  const showForm = overlayMode === "all" || overlayMode === "form";

  const canRenderSuspectImage =
    capture.status === "OK" && Boolean(screenshotSrc) && !suspectImgError;

  const sandboxStatusNote =
    capture.status === "BLOCKED_SSRF"
      ? "SSRF Guard đã chặn kết nối tới dải IP nội bộ / cloud metadata."
      : capture.status === "TIMEOUT"
        ? "Playwright Sandbox vượt quá giới hạn timeout khi tải trang."
        : capture.status === "UNREACHABLE"
          ? "Không thể truy cập trang mục tiêu từ Sandbox cô lập."
          : "Chưa có ảnh chụp màn hình khả dụng cho hồ sơ này.";

  return (
    <Card>
      <CardHeader className="flex flex-col justify-between gap-3 border-b bs-border pb-3 sm:flex-row sm:items-center">
        <CardTitle className="text-[14px]">
          Đối sánh Side-by-Side &amp; Lớp phủ Bounding Box (1280×720 · 0..1)
        </CardTitle>

        <div
          className="flex flex-wrap items-center gap-1.5"
          role="group"
          aria-label="Điều khiển lớp phủ Bounding Box"
        >
          <button
            type="button"
            data-active={overlayMode === "all"}
            onClick={() => setOverlayMode("all")}
            className="bs-pill inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium bs-ink"
          >
            <Eye className="h-3 w-3" aria-hidden="true" />
            <span>Tất cả khung</span>
          </button>
          <button
            type="button"
            data-active={overlayMode === "logo"}
            disabled={!l2.logo_bbox}
            onClick={() => setOverlayMode("logo")}
            className="bs-pill inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium bs-ink disabled:cursor-not-allowed disabled:opacity-40"
          >
            <span>Chỉ Logo</span>
          </button>
          <button
            type="button"
            data-active={overlayMode === "form"}
            disabled={!l3.form_bbox}
            onClick={() => setOverlayMode("form")}
            className="bs-pill inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium bs-ink disabled:cursor-not-allowed disabled:opacity-40"
          >
            <span>Chỉ Form</span>
          </button>
          <button
            type="button"
            data-active={overlayMode === "none"}
            onClick={() => setOverlayMode("none")}
            className="bs-pill inline-flex items-center gap-1 px-2.5 py-1 text-[11px] font-medium bs-muted"
          >
            <EyeOff className="h-3 w-3" aria-hidden="true" />
            <span>Ẩn khung</span>
          </button>
        </div>
      </CardHeader>

      <CardContent className="space-y-4 pt-4">
        <div className="grid gap-4 lg:grid-cols-2">
          {/* Left: Suspected Capture + Bounding Box */}
          <div className="space-y-2">
            <div className="flex min-h-6 flex-wrap items-center justify-between gap-2 text-[12px]">
              <div className="flex items-center gap-2 font-medium bs-ink">
                <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Trang nghi ngờ (Playwright Sandbox)</span>
              </div>
              <span className="font-mono-tech text-[11px] bs-muted">
                {capture.status} · HTTP {capture.http_status ?? "—"} · {capture.capture_ms}ms
              </span>
            </div>

            <div className="relative aspect-video w-full overflow-hidden rounded-[6px] border bs-border bs-panel">
              {canRenderSuspectImage && screenshotSrc ? (
                <img
                  src={screenshotSrc}
                  alt={`Ảnh chụp trang nghi ngờ ${l1.registered_domain}`}
                  onError={() => setSuspectImgError(true)}
                  className="h-full w-full object-cover"
                />
              ) : (
                <div className="flex h-full w-full flex-col items-center justify-center gap-1.5 p-6 text-center">
                  <span className="font-mono-tech text-[11px] uppercase tracking-wider bs-muted">
                    Sandbox Status · {capture.status}
                  </span>
                  <span className="font-mono-tech text-[13px] font-medium bs-ink">
                    {l1.registered_domain}
                  </span>
                  <span className="max-w-sm text-[12px] bs-muted">
                    {sandboxStatusNote}
                  </span>
                </div>
              )}

              <NormalizedBboxLayer
                logoBbox={l2.logo_bbox}
                formBbox={l3.form_bbox}
                biometricBbox={l3.biometric_bbox}
                logoStyle={logoStyle}
                showLogo={showLogo}
                showForm={showForm}
                highlighted={null}
              />

              {canRenderSuspectImage && screenshotSrc && (
                <button
                  type="button"
                  onClick={() => setZoomTarget("suspect")}
                  className="absolute bottom-2 right-2 z-10 inline-flex items-center gap-1 rounded-[4px] bg-black/70 px-2 py-1 text-[11px] font-medium text-white transition-opacity hover:bg-black/90"
                  aria-label="Phóng to ảnh trang nghi ngờ"
                >
                  <Maximize2 className="h-3 w-3" aria-hidden="true" />
                  <span>Phóng to</span>
                </button>
              )}
            </div>
          </div>

          {/* Right: Official Brand Reference */}
          <div className="space-y-2">
            <div className="flex min-h-6 flex-wrap items-center justify-between gap-2 text-[12px]">
              <div className="flex items-center gap-2 font-medium bs-ink">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{officialRef.label}</span>
              </div>
              <Badge variant="benign" className="font-mono-tech text-[10px]">
                <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                <span>
                  {officialRef.isFallback
                    ? "Fallback Hệ sinh thái MoMo"
                    : "Allowlist chính chủ"}
                </span>
              </Badge>
            </div>

            <div className="relative aspect-video w-full overflow-hidden rounded-[6px] border bs-border bs-panel">
              {officialSrc && !officialImgError ? (
                <>
                  <img
                    src={officialSrc}
                    alt={officialRef.label}
                    onError={() => setOfficialImgError(true)}
                    className="h-full w-full object-cover"
                  />
                  <button
                    type="button"
                    onClick={() => setZoomTarget("official")}
                    className="absolute bottom-2 right-2 z-10 inline-flex items-center gap-1 rounded-[4px] bg-black/70 px-2 py-1 text-[11px] font-medium text-white transition-opacity hover:bg-black/90"
                    aria-label="Phóng to ảnh giao diện chính chủ"
                  >
                    <Maximize2 className="h-3 w-3" aria-hidden="true" />
                    <span>Phóng to</span>
                  </button>
                </>
              ) : (
                <div className="flex h-full w-full flex-col items-center justify-center gap-1.5 p-6 text-center">
                  <span className="font-mono-tech text-[12px] font-medium bs-ink">
                    momo.vn · Allowlist Chính Chủ
                  </span>
                  <span className="text-[12px] bs-muted">
                    {l2.matched_reference ?? "Hệ sinh thái MoMo & Đối tác liên kết"}
                  </span>
                </div>
              )}
            </div>
          </div>
        </div>

        {middleSlot}

        {/* Domain, TLS & Redirect Chain Comparison Strip */}
        <div className="grid gap-3 rounded-[6px] border bs-border bs-panel p-3 text-[12px] md:grid-cols-3">
          <div className="min-w-0 space-y-1">
            <div className="flex items-center gap-1.5 font-medium bs-ink">
              <Globe className="h-3.5 w-3.5 bs-muted" aria-hidden="true" />
              <span>Đối chiếu Tên miền &amp; Allowlist</span>
            </div>
            <div className="font-mono-tech text-[12px] bs-ink">
              {l1.registered_domain}
            </div>
            <div className="text-[11px] bs-muted">
              {l1.is_allowlisted
                ? "Thuộc Allowlist chính chủ MoMo"
                : "Ngoài Allowlist đối tác MoMo"}
            </div>
          </div>

          <div className="min-w-0 space-y-1">
            <div className="flex items-center gap-1.5 font-medium bs-ink">
              <Lock className="h-3.5 w-3.5 bs-muted" aria-hidden="true" />
              <span>Chứng chỉ TLS / HTTPS</span>
            </div>
            <div className="font-mono-tech text-[12px] bs-ink">
              {capture.tls_valid ? "TLS Hợp lệ" : "Không hợp lệ / Không HTTPS"}
            </div>
            <div className="truncate text-[11px] bs-muted" title={capture.tls_issuer ?? ""}>
              {capture.tls_issuer ?? "Không có thông tin CA"} · HTTPS không đồng nghĩa chính chủ
            </div>
          </div>

          <div className="min-w-0 space-y-1">
            <div className="flex items-center gap-1.5 font-medium bs-ink">
              <GitBranch className="h-3.5 w-3.5 bs-muted" aria-hidden="true" />
              <span>
                Chuỗi chuyển hướng ({capture.redirect_chain.length} bước)
              </span>
            </div>
            <div className="space-y-0.5">
              {capture.redirect_chain.length > 0 ? (
                capture.redirect_chain.map((hop, idx) => (
                  <div
                    key={`${hop}-${idx}`}
                    className="font-mono-tech truncate text-[11px] bs-muted"
                    title={hop}
                  >
                    {idx + 1}. {hop}
                  </div>
                ))
              ) : (
                <div className="font-mono-tech truncate text-[11px] bs-muted">
                  {capture.final_url ?? item.input_url}
                </div>
              )}
            </div>
          </div>
        </div>
      </CardContent>

      {/* Forensic Lightbox Modal */}
      {zoomTarget && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Xem phóng to bằng chứng trực quan"
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-sm"
          onClick={() => setZoomTarget(null)}
        >
          <div
            className="w-full max-w-[1080px] space-y-3 rounded-[8px] border bs-border bs-surface p-4 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-[13px] font-semibold bs-ink">
                {zoomTarget === "suspect"
                  ? `Trang nghi ngờ · ${l1.registered_domain}`
                  : officialRef.label}
              </div>
              <div className="flex items-center gap-2">
                {zoomTarget === "suspect" && (
                  <div className="flex items-center gap-1">
                    {(
                      [
                        ["all", "Tất cả"],
                        ["logo", "Logo"],
                        ["form", "Form"],
                        ["none", "Ẩn"],
                      ] as const
                    ).map(([mode, text]) => (
                      <button
                        key={mode}
                        type="button"
                        data-active={overlayMode === mode}
                        onClick={() => setOverlayMode(mode)}
                        className="bs-pill px-2 py-0.5 text-[11px] font-medium bs-ink"
                      >
                        {text}
                      </button>
                    ))}
                  </div>
                )}
                <button
                  type="button"
                  onClick={() => setZoomTarget(null)}
                  className="bs-btn-secondary inline-flex h-7 items-center gap-1 px-2.5 text-[12px]"
                  aria-label="Đóng phóng to"
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Đóng (Esc)</span>
                </button>
              </div>
            </div>

            <div className="relative aspect-video w-full overflow-hidden rounded-[6px] border bs-border bs-panel">
              {zoomTarget === "suspect" && screenshotSrc ? (
                <>
                  <img
                    src={screenshotSrc}
                    alt={`Phóng to ${l1.registered_domain}`}
                    className="h-full w-full object-cover"
                  />
                  <NormalizedBboxLayer
                    logoBbox={l2.logo_bbox}
                    formBbox={l3.form_bbox}
                    biometricBbox={l3.biometric_bbox}
                    logoStyle={logoStyle}
                    showLogo={showLogo}
                    showForm={showForm}
                    highlighted={null}
                  />
                </>
              ) : (
                officialSrc && (
                  <img
                    src={officialSrc}
                    alt={officialRef.label}
                    className="h-full w-full object-cover"
                  />
                )
              )}
            </div>
          </div>
        </div>
      )}
    </Card>
  );
}
