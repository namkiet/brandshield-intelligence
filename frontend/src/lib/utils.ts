import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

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
  return iso.replace("T", " ").replace("+07:00", " (+07)");
}
