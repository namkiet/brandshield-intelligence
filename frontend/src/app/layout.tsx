import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "BrandShield Intelligence — Pre-transaction Anti-Phishing",
  description: "Hệ thống phát hiện website giả mạo thương hiệu & lừa đảo trực tuyến (MoMo Tech Contest 2026).",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <body className="min-h-screen bg-slate-950 text-slate-100 antialiased">
        {children}
      </body>
    </html>
  );
}
