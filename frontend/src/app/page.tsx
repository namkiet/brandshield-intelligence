export default function HomePage() {
  const useMock = process.env.NEXT_PUBLIC_USE_MOCK !== "false";

  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center px-6 py-16">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 shadow-xl">
        <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-pink-500/30 bg-pink-500/10 px-3 py-1 text-xs font-medium text-pink-300">
          BrandShield Intelligence • MoMo Tech Contest 2026
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-white">
          Deploy Smoke Test Thành Công
        </h1>
        <p className="mt-3 text-sm leading-relaxed text-slate-300">
          Khung Next.js trên Vercel đã kết nối sẵn sàng với Monorepo{" "}
          <code className="rounded bg-slate-800 px-1.5 py-0.5 text-pink-300">
            brandshield-intelligence
          </code>
          . Chế độ hiện tại:{" "}
          <code className="rounded bg-slate-800 px-1.5 py-0.5 text-emerald-300">
            NEXT_PUBLIC_USE_MOCK={String(useMock)}
          </code>
        </p>

        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Màn hình 1
            </p>
            <p className="mt-1 text-sm font-medium text-white">Quick Check</p>
            <p className="mt-1 text-xs text-slate-400">Quét URL & 8 mẫu 1-Click</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Màn hình 2
            </p>
            <p className="mt-1 text-sm font-medium text-white">SecOps Triage</p>
            <p className="mt-1 text-xs text-slate-400">Side-by-Side & Evidence PDF</p>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Màn hình 3
            </p>
            <p className="mt-1 text-sm font-medium text-white">Benchmark Lab</p>
            <p className="mt-1 text-xs text-slate-400">Baseline vs. BrandShield AI</p>
          </div>
        </div>
      </div>
    </main>
  );
}
