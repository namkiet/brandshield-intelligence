import {
  INITIAL_MOCK_CASES,
  MOCK_BENCHMARK,
  buildMockScanResult,
} from "@/lib/mock-data";
import type {
  BenchmarkReport,
  CasesListResponse,
  HealthResponse,
  ReviewPatchRequest,
  ReviewStatus,
  ScanRequest,
  ScanResult,
  Verdict,
} from "@/lib/types";

export const USE_MOCK = process.env.NEXT_PUBLIC_USE_MOCK !== "false";
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  "https://namkiett-brandshield-backend.hf.space";
const API_KEY = process.env.NEXT_PUBLIC_API_KEY || "";

export function getApiAuthHeaders(): Record<string, string> {
  return API_KEY ? { "x-api-key": API_KEY } : {};
}

export function resolveArtifactUrl(url: string | null | undefined): string | null {
  if (!url) return null;
  const trimmed = url.trim();
  if (!trimmed) return null;
  if (
    trimmed.startsWith("http://") ||
    trimmed.startsWith("https://") ||
    trimmed.startsWith("data:") ||
    trimmed.startsWith("/mock-assets/")
  ) {
    return trimmed;
  }
  if (trimmed.startsWith("/")) {
    return `${API_BASE_URL.replace(/\/$/, "")}${trimmed}`;
  }
  return trimmed;
}

const delay = (ms: number, signal?: AbortSignal) =>
  new Promise<void>((resolve, reject) => {
    if (signal?.aborted) {
      reject(signal.reason ?? createAbortError());
      return;
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    if (
      typeof timer === "object" &&
      timer !== null &&
      "unref" in timer &&
      typeof (timer as { unref?: unknown }).unref === "function"
    ) {
      (timer as { unref: () => void }).unref();
    }
    const onAbort = () => {
      if (typeof clearTimeout === "function") clearTimeout(timer);
      reject(signal?.reason ?? createAbortError());
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });

export const DEFAULT_REQUEST_TIMEOUT_MS = 45000;
const RETRY_503_DELAY_MS = 800;

function createAbortError(): Error {
  if (typeof DOMException !== "undefined") {
    return new DOMException("The operation was aborted.", "AbortError");
  }
  const err = new Error("The operation was aborted.");
  err.name = "AbortError";
  return err;
}

export async function fetchWithTimeoutAndRetry(
  input: RequestInfo | URL,
  init: RequestInit = {},
  options?: { timeoutMs?: number; retryDelayMs?: number; retryOn503?: boolean }
): Promise<Response> {
  const timeoutMs = options?.timeoutMs ?? DEFAULT_REQUEST_TIMEOUT_MS;
  const retryDelayMs = options?.retryDelayMs ?? RETRY_503_DELAY_MS;
  const retryOn503 = options?.retryOn503 ?? true;
  const callerSignal = init.signal ?? undefined;
  const deadline = Date.now() + timeoutMs;

  for (let attempt = 0; attempt < 2; attempt++) {
    if (callerSignal?.aborted) {
      throw callerSignal.reason ?? createAbortError();
    }

    const attemptController = new AbortController();
    let timedOut = false;
    const onCallerAbort = () => {
      attemptController.abort(callerSignal?.reason ?? createAbortError());
    };
    callerSignal?.addEventListener("abort", onCallerAbort, { once: true });

    const remainingMs = Math.max(0, deadline - Date.now());
    const timer = setTimeout(() => {
      timedOut = true;
      attemptController.abort();
    }, remainingMs);
    if (
      typeof timer === "object" &&
      timer !== null &&
      "unref" in timer &&
      typeof (timer as { unref?: unknown }).unref === "function"
    ) {
      (timer as { unref: () => void }).unref();
    }

    try {
      let requestInit: RequestInit = { ...init, signal: attemptController.signal };
      if (API_KEY) {
        const headers = new Headers(init.headers);
        if (!headers.has("x-api-key")) {
          headers.set("x-api-key", API_KEY);
        }
        requestInit = { ...requestInit, headers };
      }
      const res = await fetch(input, requestInit);
      clearTimeout(timer);
      if (callerSignal?.aborted) {
        throw callerSignal.reason ?? createAbortError();
      }
      if (retryOn503 && res.status === 503 && attempt === 0) {
        if (retryDelayMs > 0) {
          await delay(retryDelayMs, callerSignal);
        }
        continue;
      }
      return res;
    } catch (err) {
      if (callerSignal?.aborted) {
        throw callerSignal.reason ?? createAbortError();
      }
      if (timedOut) {
        throw new Error(
          "Yêu cầu quá thời gian chờ (45s). Máy chủ AI có thể đang khởi động lại, vui lòng thử lại."
        );
      }
      throw err;
    } finally {
      clearTimeout(timer);
      callerSignal?.removeEventListener("abort", onCallerAbort);
    }
  }

  throw new Error("Yêu cầu thất bại sau khi thử lại.");
}

async function getErrorMessage(res: Response, fallback: string): Promise<string> {
  const body = await res.text();
  if (!body) return fallback;

  try {
    const parsed = JSON.parse(body) as Record<string, unknown>;
    const detail = parsed.detail;
    if (typeof detail === "string" && detail.trim()) return detail;
    if (detail && typeof detail === "object" && !Array.isArray(detail)) {
      const detailMessage = (detail as Record<string, unknown>).message;
      if (typeof detailMessage === "string" && detailMessage.trim()) {
        return detailMessage;
      }
    }

    for (const candidate of [parsed.message, parsed.error]) {
      if (typeof candidate === "string" && candidate.trim()) return candidate;
    }
  } catch {
    // Keep plain-text API errors readable.
  }

  return body;
}

export async function checkHealth(): Promise<HealthResponse> {
  if (USE_MOCK) {
    return {
      status: "ok",
      service: "brandshield-mock",
      version: "1.0.0",
      chromium_ready: true,
      onnx_ready: true,
      uptime_sec: 124.5,
    };
  }
  const res = await fetchWithTimeoutAndRetry(`${API_BASE_URL}/health`, {
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}

export async function scanUrl(
  payload: ScanRequest,
  existingCases: ScanResult[] = INITIAL_MOCK_CASES
): Promise<ScanResult> {
  if (USE_MOCK) {
    await delay(420);
    return buildMockScanResult(
      payload.url,
      payload.source ?? "QUICK_CHECK",
      existingCases
    );
  }
  const res = await fetchWithTimeoutAndRetry(`${API_BASE_URL}/api/v1/scan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    throw new Error(
      await getErrorMessage(res, `Scan failed with HTTP ${res.status}`)
    );
  }
  return res.json();
}

export async function getCases(
  params?: {
    verdict?: Verdict | "ALL";
    review_status?: ReviewStatus | "ALL";
    limit?: number;
    offset?: number;
  },
  signal?: AbortSignal
): Promise<CasesListResponse> {
  if (USE_MOCK) {
    let items = [...INITIAL_MOCK_CASES];
    if (params?.verdict && params.verdict !== "ALL") {
      items = items.filter((c) => c.decision.verdict === params.verdict);
    }
    if (params?.review_status && params.review_status !== "ALL") {
      items = items.filter((c) => c.review.status === params.review_status);
    }
    return {
      total: items.length,
      limit: params?.limit ?? 50,
      offset: params?.offset ?? 0,
      summary_counts: {
        IMPOSTOR_SUSPECTED: INITIAL_MOCK_CASES.filter(
          (c) => c.decision.verdict === "IMPOSTOR_SUSPECTED"
        ).length,
        ABSTAIN_NEEDS_REVIEW: INITIAL_MOCK_CASES.filter(
          (c) => c.decision.verdict === "ABSTAIN_NEEDS_REVIEW"
        ).length,
        BENIGN: INITIAL_MOCK_CASES.filter(
          (c) => c.decision.verdict === "BENIGN"
        ).length,
      },
      items: items.slice(
        params?.offset ?? 0,
        (params?.offset ?? 0) + (params?.limit ?? 50)
      ),
    };
  }

  const query = new URLSearchParams();
  if (params?.verdict && params.verdict !== "ALL") {
    query.set("verdict", params.verdict);
  }
  if (params?.review_status && params.review_status !== "ALL") {
    query.set("review_status", params.review_status);
  }
  if (params?.limit) query.set("limit", String(params.limit));
  if (params?.offset) query.set("offset", String(params.offset));

  const res = await fetchWithTimeoutAndRetry(
    `${API_BASE_URL}/api/v1/cases?${query.toString()}`,
    {
      cache: "no-store",
      signal,
    }
  );
  if (!res.ok) {
    throw new Error(
      await getErrorMessage(res, `Failed to fetch cases: HTTP ${res.status}`)
    );
  }
  return res.json();
}

// The API has no GET-by-ID route; resolve deep links through its paginated list.
export async function findCaseById(
  caseId: string,
  signal?: AbortSignal
): Promise<ScanResult | null> {
  let offset = 0;
  while (true) {
    signal?.throwIfAborted();
    const page = await getCases({ limit: 100, offset }, signal);
    const match = page.items.find((item) => item.case_id === caseId);
    if (match) return match;
    const nextOffset = page.offset + page.limit;
    if (nextOffset >= page.total) return null;
    if (nextOffset <= offset || page.items.length === 0) {
      throw new Error("Case lookup could not advance through API pages");
    }
    offset = nextOffset;
  }
}

export async function reviewCase(
  caseId: string,
  patch: ReviewPatchRequest
): Promise<{ case_id: string; review: ScanResult["review"] }> {
  if (USE_MOCK) {
    await delay(150);
    return {
      case_id: caseId,
      review: {
        status: patch.status,
        analyst_note: patch.analyst_note,
        reviewed_by: patch.reviewed_by,
        reviewed_at: new Date().toISOString(),
      },
    };
  }
  const res = await fetchWithTimeoutAndRetry(
    `${API_BASE_URL}/api/v1/cases/${caseId}/review`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    }
  );
  if (!res.ok) {
    throw new Error(
      await getErrorMessage(res, `Failed to review case: HTTP ${res.status}`)
    );
  }
  return res.json();
}

export async function getBenchmark(): Promise<BenchmarkReport> {
  if (USE_MOCK) {
    return MOCK_BENCHMARK;
  }
  const res = await fetchWithTimeoutAndRetry(`${API_BASE_URL}/api/v1/benchmark`, {
    cache: "no-store",
  });
  if (!res.ok) {
    throw new Error(
      await getErrorMessage(res, `Failed to fetch benchmark: HTTP ${res.status}`)
    );
  }
  return res.json();
}
