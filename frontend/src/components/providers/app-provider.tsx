"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { INITIAL_MOCK_CASES } from "@/lib/mock-data";
import { checkHealth, getCases, USE_MOCK } from "@/lib/api";
import type { CaseReview, ScanResult } from "@/lib/types";

export type ThemeMode = "dark" | "light";

interface AppContextValue {
  theme: ThemeMode;
  toggleTheme: () => void;
  demoLoggedIn: boolean;
  toggleDemoAuth: () => void;
  cases: ScanResult[];
  activeScan: ScanResult;
  setActiveScan: (result: ScanResult) => void;
  upsertCase: (result: ScanResult) => void;
  updateCaseReview: (caseId: string, review: CaseReview) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<ThemeMode>("light");
  const [demoLoggedIn, setDemoLoggedIn] = useState(false);
  const [cases, setCases] = useState<ScanResult[]>(INITIAL_MOCK_CASES);
  const [activeScan, setActiveScan] = useState<ScanResult>(
    INITIAL_MOCK_CASES[0]
  );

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
            parsed[prev.case_id] ? { ...prev, review: parsed[prev.case_id] } : prev
          );
        }
      } catch {
        // Ignore malformed localStorage cache
      }
    } else {
      getCases({ limit: 50 })
        .then((res) => {
          if (res.items.length > 0) {
            setCases(res.items);
            setActiveScan(res.items[0]);
          }
        })
        .catch(() => {});
    }

    // Silent pre-warm call (noop in Mock mode, wakes HF Spaces in Live mode)
    checkHealth().catch(() => {});
  }, []);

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

  const upsertCase = (result: ScanResult) => {
    setCases((prev) => {
      const exists = prev.some((c) => c.case_id === result.case_id);
      if (exists) {
        return prev.map((c) => (c.case_id === result.case_id ? result : c));
      }
      return [result, ...prev];
    });
  };

  const updateCaseReview = (caseId: string, review: CaseReview) => {
    setCases((prev) =>
      prev.map((c) => (c.case_id === caseId ? { ...c, review } : c))
    );
    setActiveScan((prev) =>
      prev.case_id === caseId ? { ...prev, review } : prev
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
