"use client";

import { usePathname } from "next/navigation";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const isWorkbench = Boolean(pathname && pathname.startsWith("/cases/"));

  return (
    <div
      className={
        isWorkbench
          ? "flex min-h-screen flex-col lg:flex-row"
          : "flex min-h-screen flex-col"
      }
    >
      <Navbar isWorkbench={isWorkbench} />
      <main
        className={
          isWorkbench
            ? "bs-workbench-zoom min-w-0 w-full flex-1 px-4 py-3"
            : "mx-auto w-full max-w-[1400px] flex-1 px-5 py-5 lg:px-8"
        }
      >
        {children}
      </main>
      {!isWorkbench && <Footer />}
    </div>
  );
}
