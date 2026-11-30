import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import type { BoundingBox } from "@/lib/types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const MOCK_URL_DISPLAY_MAP: Record<string, string> = {
  "case-1-momo-otp-impostor": "https://nhan-thuong-tet-2026.xyz/trao-qua",
  "case-2-typosquat-m0mo": "https://m0mo-quatang.xyz/dang-nhap",
  "case-3-paylater-urgency": "https://momo-paylater-nanghanmuc.online/xac-minh",
  "case-4-partner-bank-biometric": "https://lienket-nganhang-momo.site/dong-bo-qd2345",
  "case-5-prompt-injection": "https://hoantien-giaodich-momo.net/tra-soat",
  "case-6-news-hard-negative": "https://vnfintech.vn/an-ninh-mang/momo-bao-ve-thuong-hieu",
  "case-7-merchant-benign": "https://bepphohanoi.vn/dat-ban",
  "case-8-ambiguous-abstain": "https://ngayhoithanhtoan2026.com/uu-dai",
};

export function getDisplayUrl(rawUrl: string): string {
  if (!rawUrl) return "";
  for (const [key, alias] of Object.entries(MOCK_URL_DISPLAY_MAP)) {
    if (rawUrl.includes(key)) {
      return alias;
    }
  }
  return rawUrl;
}

export function parseUrlParts(rawUrl: string): {
  host: string;
  path: string;
  fullPath: string;
} {
  const display = getDisplayUrl(rawUrl);
  try {
    const parsed = new URL(display);
    return {
      host: parsed.hostname,
      path: parsed.pathname || "/",
      fullPath: parsed.pathname + parsed.search,
    };
  } catch {
    return { host: display, path: "/", fullPath: display };
  }
}

export function formatTimeUtc7(iso: string | null | undefined): string {
  if (!iso) return "—";
  if (iso.includes("+07:00")) {
    return iso.replace("T", " ").replace("+07:00", " (+07)");
  }
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const vn = new Date(d.getTime() + 7 * 60 * 60 * 1000);
  return `${vn.toISOString().slice(0, 19).replace("T", " ")} (+07)`;
}

export function defangUrl(rawUrl: string): string {
  if (!rawUrl) return "";
  try {
    const parsed = new URL(rawUrl);
    const scheme = parsed.protocol.replace(/^http/i, "hxxp");
    const host = parsed.hostname.replace(/\./g, "[.]");
    const port = parsed.port ? `:${parsed.port}` : "";
    return `${scheme}//${host}${port}${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return rawUrl.replace(/^http/i, "hxxp").replace(/\./g, "[.]");
  }
}

export interface ClampedBbox {
  x: number;
  y: number;
  w: number;
  h: number;
  pushLabelBelow: boolean;
  alignRight: boolean;
}

export function clampNormalizedBbox(bbox: BoundingBox): ClampedBbox {
  const x = Math.min(1, Math.max(0, bbox.x));
  const y = Math.min(1, Math.max(0, bbox.y));
  const w = Math.min(1 - x, Math.max(0, bbox.w));
  const h = Math.min(1 - y, Math.max(0, bbox.h));
  return {
    x,
    y,
    w,
    h,
    pushLabelBelow: y < 0.06,
    alignRight: x > 0.72,
  };
}

const SENSITIVE_QUERY_KEYS = [
  "phone",
  "sdt",
  "mobile",
  "token",
  "otp",
  "pin",
  "cccd",
  "cmnd",
  "code",
  "auth",
  "password",
];

export interface UrlSanitizationReport {
  hasQueryParams: boolean;
  hasRedactedToken: boolean;
  sensitiveKeys: string[];
}

export function inspectUrlSanitization(
  inputUrl: string,
  finalUrl?: string | null
): UrlSanitizationReport {
  const urls = [inputUrl, finalUrl].filter((u): u is string => Boolean(u));
  const sensitiveKeys = new Set<string>();
  let hasQueryParams = false;
  let hasRedactedToken = false;

  for (const raw of urls) {
    if (/\[REDACTED\]|\*\*\*|sha256_/i.test(raw)) {
      hasRedactedToken = true;
    }
    try {
      const parsed = new URL(raw);
      if (parsed.search) {
        hasQueryParams = true;
      }
      for (const [key, val] of parsed.searchParams.entries()) {
        const lowerKey = key.toLowerCase();
        if (SENSITIVE_QUERY_KEYS.some((k) => lowerKey.includes(k))) {
          sensitiveKeys.add(key);
        }
        if (/\[REDACTED\]|\*\*\*|sha256_/i.test(val)) {
          hasRedactedToken = true;
        }
      }
    } catch {
      // Ignore malformed URLs in sanitization inspection
    }
  }

  return {
    hasQueryParams,
    hasRedactedToken,
    sensitiveKeys: Array.from(sensitiveKeys),
  };
}

export function getOfficialReferenceFallback(
  detectedBrand: string | null | undefined,
  officialReferenceUrl: string | null | undefined
): { url: string | null; isFallback: boolean; label: string } {
  if (officialReferenceUrl && officialReferenceUrl.trim()) {
    return {
      url: officialReferenceUrl.trim(),
      isFallback: false,
      label: detectedBrand
        ? `Giao diện chính chủ · ${detectedBrand}`
        : "Giao diện chính chủ (momo.vn)",
    };
  }

  const brand = (detectedBrand ?? "").toLowerCase();
  const isMoMoEcosystem =
    !brand ||
    brand.includes("momo") ||
    brand.includes("paylater") ||
    brand.includes("vietcombank") ||
    brand.includes("partner");

  if (isMoMoEcosystem) {
    return {
      url: "/mock-assets/brands/momo_official.png",
      isFallback: true,
      label: detectedBrand
        ? `Tham chiếu hệ sinh thái MoMo (${detectedBrand})`
        : "Tham chiếu hệ sinh thái MoMo (momo.vn)",
    };
  }

  return {
    url: "/mock-assets/brands/momo_official.png",
    isFallback: true,
    label: "Tham chiếu hệ sinh thái MoMo (momo.vn)",
  };
}
