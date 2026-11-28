"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Moon, Sun } from "lucide-react";
import { useAppState } from "@/components/providers/app-provider";
import { USE_MOCK } from "@/lib/api";
import { cn } from "@/lib/utils";

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const { theme, toggleTheme, demoLoggedIn, toggleDemoAuth, cases } =
    useAppState();

  const navItems = [
    {
      href: "/cases",
      label: "SecOps Triage",
      badge: cases.length,
      match: (p: string) => p.startsWith("/cases"),
    },
    {
      href: "/",
      label: "On-Demand Scan",
      match: (p: string) => p === "/",
    },
    {
      href: "/benchmark",
      label: "Benchmark Lab",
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

  return (
    <header className="sticky top-0 z-20 border-b bs-border bs-ground">
      <div className="mx-auto flex h-[58px] max-w-[1280px] items-center justify-between gap-4 px-5 lg:px-8">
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

        <nav className="flex items-center gap-4 sm:gap-6" aria-label="Điều hướng chính">
          {navItems.map((item) => {
            const isActive = item.match(pathname);
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={cn(
                  "relative inline-flex h-[58px] items-center text-[13px] font-medium transition-colors sm:text-[14px]",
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
  );
}
