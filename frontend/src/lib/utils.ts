import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function parseUrlParts(rawUrl: string): {
  host: string;
  path: string;
  fullPath: string;
} {
  try {
    const parsed = new URL(rawUrl);
    const shortPath = parsed.pathname.replace(/^\/brandshield-(mocks|intelligence)/, "") || "/";
    return {
      host: parsed.hostname,
      path: shortPath,
      fullPath: parsed.pathname + parsed.search,
    };
  } catch {
    return { host: rawUrl, path: "/", fullPath: rawUrl };
  }
}

export function formatTimeUtc7(iso: string | null | undefined): string {
  if (!iso) return "—";
  return iso.replace("T", " ").replace("+07:00", " (+07)");
}
