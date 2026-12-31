interface LoadingStateProps {
  label?: string;
  rows?: number;
}

export function LoadingState({
  label = "Loading workspace data...",
  rows = 4,
}: LoadingStateProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-6"
    >
      <div className="mb-5 flex items-center gap-3">
        <span
          aria-hidden="true"
          className="h-4 w-4 animate-spin rounded-full border-2 border-[var(--border-strong)] border-t-[var(--accent-crimson)]"
        />
        <span className="text-sm text-[var(--text-secondary)]">{label}</span>
      </div>
      <div className="space-y-3" aria-hidden="true">
        {Array.from({ length: rows }).map((_, index) => (
          <div
            key={index}
            className="h-4 rounded bg-[var(--bg-elevated)]"
            style={{ width: `${92 - index * 10}%` }}
          />
        ))}
      </div>
    </div>
  );
}
