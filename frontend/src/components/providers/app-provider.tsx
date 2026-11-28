"use client";

import React, { createContext, useContext, useEffect, useState } from "react";
import { INITIAL_MOCK_CASES } from "@/lib/mock-data";
import { checkHealth } from "@/lib/api";
import type { ReviewStatus, ScanResult } from "@/lib/types";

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
  updateCaseReview: (
    caseId: string,
    status: ReviewStatus,
    analystNote: string
  ) => void;
}

const AppContext = createContext<AppContextValue | null>(null);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [theme, setTheme] = useState<ThemeMode>("dark");
  const [demoLoggedIn, setDemoLoggedIn] = useState(false);
  const [cases, setCases] = useState<ScanResult[]>(INITIAL_MOCK_CASES);
  const [activeScan, setActiveScan] = useState<ScanResult>(
    INITIAL_MOCK_CASES[0]
  );

  useEffect(() => {
    const saved = window.localStorage.getItem("bs_theme") as ThemeMode | null;
    const initial: ThemeMode = saved === "light" ? "light" : "dark";
    setTheme(initial);
    document.documentElement.dataset.theme = initial;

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

  const updateCaseReview = (
    caseId: string,
    status: ReviewStatus,
    analystNote: string
  ) => {
    const reviewedAt = new Date().toISOString();
    const reviewedBy = "secops-demo@brandshield.local";
    setCases((prev) =>
      prev.map((c) =>
        c.case_id === caseId
          ? {
              ...c,
              review: {
                status,
                analyst_note: analystNote,
                reviewed_by: reviewedBy,
                reviewed_at: reviewedAt,
              },
            }
          : c
      )
    );
    setActiveScan((prev) =>
      prev.case_id === caseId
        ? {
            ...prev,
            review: {
              status,
              analyst_note: analystNote,
              reviewed_by: reviewedBy,
              reviewed_at: reviewedAt,
            },
          }
        : prev
    );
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
