"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import {
  BarChart3,
  LayoutList,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  ScanSearch,
  Sun,
} from "lucide-react";
import { useAppState } from "@/components/providers/app-provider";
import { USE_MOCK } from "@/lib/api";
import { cn } from "@/lib/utils";

export function Navbar({ isWorkbench = false }: { isWorkbench?: boolean }) {
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { theme, toggleTheme, demoLoggedIn, toggleDemoAuth, cases } =
    useAppState();

  const navItems = [
    {
      href: "/cases",
      label: "SecOps Triage",
      badge: USE_MOCK ? cases.length : undefined,
      icon: LayoutList,
      match: (p: string) => p.startsWith("/cases"),
    },
    {
      href: "/",
      label: "On-Demand Scan",
      icon: ScanSearch,
      match: (p: string) => p === "/",
    },
    {
      href: "/benchmark",
      label: "Benchmark Lab",
      icon: BarChart3,
      match: (p: string) => p.startsWith("/benchmark"),
    },
  ];

  const handleDemoClick = () => {
    const nextLoggedIn = !demoLoggedIn;
    toggleDemoAuth();
    if (nextLoggedIn) {
      router.push("/cases");
    }
  };

  const brandMark = (
    <svg
      width="22"
      height="22"
      viewBox="0 0 28 28"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      <path
        d="M14 2.5L24 6.5V13.8C24 19.7 19.8 24.4 14 26C8.2 24.4 4 19.7 4 13.8V6.5L14 2.5Z"
        stroke="currentColor"
        strokeWidth="1.8"
      />
      <circle cx="14" cy="13.5" r="3.2" fill="var(--bs-accent)" />
      <path
        d="M14 7.5V9.5M14 17.5V19.5M8 13.5H10M18 13.5H20"
        stroke="var(--bs-accent)"
        strokeWidth="1.6"
        strokeLinecap="square"
      />
    </svg>
  );

  return (
    <>
      {isWorkbench && (
        <aside
          aria-label="Thanh điều hướng Workbench"
          className={cn(
            "hidden shrink-0 border-r bs-border bs-ground transition-[width] duration-200 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:justify-between",
            sidebarOpen ? "w-[216px]" : "w-[54px]"
          )}
        >
          <div className="space-y-3 p-2">
            <div
              className={cn(
                "flex items-center",
                sidebarOpen ? "justify-between px-1.5" : "justify-center"
              )}
            >
              {sidebarOpen && (
                <Link href="/cases" className="flex items-center gap-2">
                  {brandMark}
                  <span className="text-[14px] font-medium tracking-tight bs-ink">
                    BrandShield
                  </span>
                </Link>
              )}
              <button
                type="button"
                onClick={() => setSidebarOpen((prev) => !prev)}
                className="group bs-btn-secondary inline-flex h-8 w-8 items-center justify-center"
                aria-label={sidebarOpen ? "Thu gọn sidebar" : "Mở rộng sidebar"}
                aria-expanded={sidebarOpen}
                title={sidebarOpen ? "Thu gọn sidebar" : "Mở rộng sidebar"}
              >
                {sidebarOpen ? (
                  <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
                ) : (
                  <>
                    <span className="group-hover:hidden">{brandMark}</span>
                    <PanelLeftOpen
                      className="hidden h-4 w-4 group-hover:block"
                      aria-hidden="true"
                    />
                  </>
                )}
              </button>
            </div>

            <nav className="space-y-1" aria-label="Điều hướng Workbench">
              {navItems.map((item) => {
                const isActive = item.match(pathname);
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={isActive ? "page" : undefined}
                    title={item.label}
                    className={cn(
                      "flex h-9 items-center rounded-[6px] text-[13px] font-medium transition-colors",
                      sidebarOpen ? "gap-2.5 px-2.5" : "justify-center px-0",
                      isActive
                        ? "bs-panel bs-ink"
                        : "bs-muted hover:bg-[var(--bs-panel)] hover:text-[var(--bs-ink)]"
                    )}
                  >
                    <Icon
                      className="h-4 w-4 shrink-0"
                      style={isActive ? { color: "var(--bs-accent)" } : undefined}
                      aria-hidden="true"
                    />
                    {sidebarOpen && (
                      <>
                        <span className="truncate">{item.label}</span>
                        {typeof item.badge === "number" && (
                          <span className="font-mono-tech ml-auto rounded-[4px] px-1.5 py-0.5 text-[10px] bs-surface bs-muted">
                            {item.badge}
                          </span>
                        )}
                      </>
                    )}
                  </Link>
                );
              })}
            </nav>
          </div>

          <div className="space-y-1.5 border-t bs-border p-2">
            <button
              type="button"
              onClick={toggleTheme}
              title={
                theme === "dark"
                  ? "Chuyển sang giao diện Sáng"
                  : "Chuyển sang giao diện Tối"
              }
              aria-label={
                theme === "dark"
                  ? "Chuyển sang giao diện Sáng"
                  : "Chuyển sang giao diện Tối"
              }
              className={cn(
                "bs-btn-secondary flex h-8 w-full items-center text-[12px]",
                sidebarOpen ? "gap-2 px-2.5" : "justify-center px-0"
              )}
            >
              {theme === "dark" ? (
                <Sun className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              ) : (
                <Moon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              )}
              {sidebarOpen && (
                <span>{theme === "dark" ? "Chế độ Sáng" : "Chế độ Tối"}</span>
              )}
            </button>

            <button
              type="button"
              onClick={handleDemoClick}
              title={demoLoggedIn ? "secops-demo · Thoát" : "Vào SecOps Demo"}
              className={cn(
                "bs-btn-secondary flex h-8 w-full items-center text-[12px]",
                sidebarOpen ? "gap-2 px-2.5" : "justify-center px-0"
              )}
            >
              <span
                className="h-2 w-2 shrink-0 rounded-full"
                style={{
                  backgroundColor: demoLoggedIn
                    ? "var(--bs-ben-dot)"
                    : "var(--bs-accent)",
                }}
                aria-hidden="true"
              />
              {sidebarOpen && (
                <span className="truncate">
                  {demoLoggedIn ? "secops-demo" : "SecOps Demo"}
                </span>
              )}
            </button>
          </div>
        </aside>
      )}

      <header
        className={cn(
          "sticky top-0 z-20 border-b bs-border bs-ground",
          isWorkbench && "lg:hidden"
        )}
      >
      <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-x-4 gap-y-1.5 px-4 py-2 sm:h-[58px] sm:flex-nowrap sm:px-5 sm:py-0 lg:px-8">
        <div className="flex items-center gap-3">
          <Link href="/cases" className="flex items-center gap-2.5">
            <svg
              width="24"
              height="24"
              viewBox="0 0 28 28"
              fill="none"
              aria-hidden="true"
            >
              <path
                d="M14 2.5L24 6.5V13.8C24 19.7 19.8 24.4 14 26C8.2 24.4 4 19.7 4 13.8V6.5L14 2.5Z"
                stroke="currentColor"
                strokeWidth="1.8"
              />
              <circle cx="14" cy="13.5" r="3.2" fill="var(--bs-accent)" />
              <path
                d="M14 7.5V9.5M14 17.5V19.5M8 13.5H10M18 13.5H20"
                stroke="var(--bs-accent)"
                strokeWidth="1.6"
                strokeLinecap="square"
              />
            </svg>
            <span className="text-[15px] font-medium tracking-tight bs-ink">
              BrandShield
            </span>
          </Link>
          <span className="font-mono-tech hidden rounded-[4px] px-2 py-0.5 text-[11px] bs-panel bs-muted sm:inline-block">
            {USE_MOCK ? "Mock v1.0" : "Live API"}
          </span>
        </div>

        <nav
          className="order-3 flex w-full items-center justify-between gap-3 border-t bs-border pt-1 sm:order-none sm:w-auto sm:justify-start sm:gap-6 sm:border-t-0 sm:pt-0"
          aria-label="Điều hướng chính"
        >
          {navItems.map((item) => {
            const isActive = item.match(pathname);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={cn(
                  "relative inline-flex h-9 items-center whitespace-nowrap text-[12px] font-medium transition-colors sm:h-[58px] sm:text-[14px]",
                  isActive ? "bs-ink" : "bs-muted hover:text-[var(--bs-ink)]"
                )}
              >
                <span>{item.label}</span>
                {typeof item.badge === "number" && (
                  <span className="font-mono-tech ml-1.5 rounded-[4px] px-1.5 py-0.5 text-[11px] bs-panel bs-muted">
                    {item.badge}
                  </span>
                )}
                {isActive && (
                  <span
                    className="absolute inset-x-0 bottom-0 h-[2px]"
                    style={{ backgroundColor: "var(--bs-accent)" }}
                    aria-hidden="true"
                  />
                )}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={toggleTheme}
            className="bs-btn-secondary inline-flex h-9 items-center gap-1.5 px-2.5 text-[13px] sm:px-3"
            aria-label={
              theme === "dark"
                ? "Chuyển sang giao diện Sáng"
                : "Chuyển sang giao diện Tối"
            }
          >
            {theme === "dark" ? (
              <Sun className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Moon className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            <span className="hidden sm:inline">
              {theme === "dark" ? "Sáng" : "Tối"}
            </span>
          </button>

          <button
            type="button"
            onClick={handleDemoClick}
            className="bs-btn-secondary inline-flex h-9 items-center gap-2 px-3 text-[13px]"
          >
            <span
              className="h-2 w-2 rounded-full"
              style={{
                backgroundColor: demoLoggedIn
                  ? "var(--bs-ben-dot)"
                  : "var(--bs-accent)",
              }}
              aria-hidden="true"
            />
            <span className="hidden md:inline">
              {demoLoggedIn ? "secops-demo · Thoát" : "Vào SecOps Demo"}
            </span>
            <span className="md:hidden">
              {demoLoggedIn ? "Demo OK" : "SecOps"}
            </span>
          </button>
        </div>
      </div>
    </header>
    </>
  );
}
