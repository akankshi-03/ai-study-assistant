export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-12">
      <div className="absolute inset-0 bg-dashboard-grid bg-[size:34px_34px] opacity-40" />
      <div className="absolute inset-x-0 top-0 h-64 bg-gradient-to-b from-amber-100/70 via-orange-50/40 to-transparent" />
      <div className="relative flex w-full max-w-6xl items-center justify-between gap-12">
        <div className="hidden max-w-xl lg:block">
          <p className="mb-4 text-sm font-semibold uppercase tracking-[0.3em] text-primary">
            AI Study Assistant
          </p>
          <h1 className="font-display text-6xl font-semibold leading-tight text-foreground">
            Read less. Learn deeper. Stay in flow.
          </h1>
          <p className="mt-6 max-w-lg text-lg text-muted-foreground">
            Upload PDFs, chat with grounded context, generate quizzes, and track progress from one focused workspace.
          </p>
        </div>
        <div className="flex w-full justify-center lg:justify-end">{children}</div>
      </div>
    </main>
  );
}
