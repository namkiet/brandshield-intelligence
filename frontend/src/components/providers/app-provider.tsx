"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
} from "react";
import { INITIAL_MOCK_CASES } from "@/lib/mock-data";
import { checkHealth, getCases, USE_MOCK } from "@/lib/api";
import type { CaseReview, CasesListResponse, ScanResult } from "@/lib/types";

export type ThemeMode = "dark" | "light";

interface AppContextValue {
  theme: ThemeMode;
  toggleTheme: () => void;
  demoLoggedIn: boolean;
  toggleDemoAuth: () => void;
  cases: ScanResult[];
  casesTotal: number | null;
  summaryCounts: CasesListResponse["summary_counts"] | null;
  casesVersion: number;
  casesLoading: boolean;
  casesError: string | null;
  refreshCases: () => Promise<void>;
  activeScan: ScanResult | null;
  setActiveScan: (result: ScanResult | null) => void;
  upsertCase: (result: ScanResult) => void;
  updateCaseReview: (caseId: string, review: CaseReview) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<ThemeMode>("light");
  const [demoLoggedIn, setDemoLoggedIn] = useState(false);
  const [cases, setCases] = useState<ScanResult[]>(
    USE_MOCK ? INITIAL_MOCK_CASES : []
  );
  const [casesTotal, setCasesTotal] = useState<number | null>(
    USE_MOCK ? INITIAL_MOCK_CASES.length : null
  );
  const [summaryCounts, setSummaryCounts] = useState<CasesListResponse["summary_counts"] | null>(null);
  const [casesVersion, setCasesVersion] = useState(0);
  const [casesLoading, setCasesLoading] = useState(!USE_MOCK);
  const [casesError, setCasesError] = useState<string | null>(null);
  const [activeScan, setActiveScan] = useState<ScanResult | null>(
    USE_MOCK ? INITIAL_MOCK_CASES[0] : null
  );
  const requestVersion = useRef(0);
  const mutationVersion = useRef(0);
  const caseMutations = useRef(new Map<string, { version: number; item: ScanResult }>());
  const reviewMutations = useRef(new Map<string, { version: number; review: CaseReview }>());

  const refreshCases = useCallback(async () => {
    if (USE_MOCK) return;
    const request = ++requestVersion.current;
    const startedAt = mutationVersion.current;
    setCasesLoading(true);
    setCasesError(null);
    try {
      const response = await getCases({ limit: 100 });
      if (request !== requestVersion.current) return;
      const merged = new Map(response.items.map((item) => [item.case_id, item]));
      const additions: ScanResult[] = [];
      for (const [id, mutation] of caseMutations.current) {
        if (mutation.version <= startedAt) continue;
        if (!merged.has(id)) additions.push(mutation.item);
        else merged.set(id, mutation.item);
      }
      const items = [...additions.reverse(), ...merged.values()].map((item) => {
        const mutation = reviewMutations.current.get(item.case_id);
        return mutation && mutation.version > startedAt
          ? { ...item, review: mutation.review }
          : item;
      });
      setCases(items);
      setCasesTotal(Math.max(response.total, items.length));
      setSummaryCounts(response.summary_counts);
      setCasesVersion((v) => v + 1);
      setActiveScan((previous) =>
        items.find((item) => item.case_id === previous?.case_id) ?? items[0] ?? null
      );
    } catch (err) {
      if (request !== requestVersion.current) return;
      setCasesError(
        err instanceof Error ? err.message : "Không thể tải hàng đợi hồ sơ"
      );
    } finally {
      if (request === requestVersion.current) setCasesLoading(false);
    }
  }, []);

  useEffect(() => {
    const saved = window.localStorage.getItem("bs_theme") as ThemeMode | null;
    const initial: ThemeMode = saved === "dark" ? "dark" : "light";
    setTheme(initial);
    document.documentElement.dataset.theme = initial;

    if (USE_MOCK) {
      try {
        const rawReviews = window.localStorage.getItem("bs_mock_reviews");
        if (rawReviews) {
          const parsed = JSON.parse(rawReviews) as Record<string, CaseReview>;
          setCases((prev) =>
            prev.map((c) => (parsed[c.case_id] ? { ...c, review: parsed[c.case_id] } : c))
          );
          setActiveScan((prev) =>
            prev && parsed[prev.case_id]
              ? { ...prev, review: parsed[prev.case_id] }
              : prev
          );
        }
      } catch {
        // Ignore malformed localStorage cache
      }
    }

    if (!USE_MOCK) {
      checkHealth().catch(() => {});
      void refreshCases();
    }
  }, [refreshCases]);

  const toggleTheme = () => {
    setTheme((prev) => {
      const next: ThemeMode = prev === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      window.localStorage.setItem("bs_theme", next);
      return next;
    });
  };

  const toggleDemoAuth = () => {
    setDemoLoggedIn((prev) => !prev);
  };

  const upsertCase = useCallback((result: ScanResult) => {
    caseMutations.current.set(result.case_id, {
      version: ++mutationVersion.current,
      item: result,
    });
    reviewMutations.current.delete(result.case_id);
    if (!USE_MOCK) setCasesError(null);
    setCases((prev) => {
      const exists = prev.some((c) => c.case_id === result.case_id);
      if (!exists) {
        setCasesTotal((t) => (t === null ? null : t + 1));
      }
      if (exists) {
        return prev.map((c) => (c.case_id === result.case_id ? result : c));
      }
      return [result, ...prev];
    });
    setCasesVersion((v) => v + 1);
    setActiveScan((previous) => previous?.case_id === result.case_id ? result : previous);
  }, []);

  const updateCaseReview = (caseId: string, review: CaseReview) => {
    reviewMutations.current.set(caseId, {
      version: ++mutationVersion.current,
      review,
    });
    setCases((prev) =>
      prev.map((c) => (c.case_id === caseId ? { ...c, review } : c))
    );
    setCasesVersion((v) => v + 1);
    setActiveScan((prev) =>
      prev?.case_id === caseId ? { ...prev, review } : prev
    );
    if (USE_MOCK) {
      try {
        const raw = window.localStorage.getItem("bs_mock_reviews");
        const next = raw ? (JSON.parse(raw) as Record<string, CaseReview>) : {};
        next[caseId] = review;
        window.localStorage.setItem("bs_mock_reviews", JSON.stringify(next));
      } catch {
        // Ignore storage quota errors
      }
    }
  };

  return (
    <AppContext.Provider
      value={{
        theme,
        toggleTheme,
        demoLoggedIn,
        toggleDemoAuth,
        cases,
        casesTotal,
        summaryCounts,
        casesVersion,
        casesLoading,
        casesError,
        refreshCases,
        activeScan,
        setActiveScan,
        upsertCase,
        updateCaseReview,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useAppState() {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useAppState must be used within AppProvider");
  }
  return ctx;
}
