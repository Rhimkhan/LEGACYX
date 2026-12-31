import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  accent?: "default" | "burgundy" | "critical" | "success";
  meta?: string;
}

const ACCENT_STYLES: Record<NonNullable<MetricCardProps["accent"]>, string> = {
  default: "text-[var(--text-secondary)] bg-[var(--bg-elevated)] border-[var(--border-subtle)]",
  burgundy: "text-[#e07a88] bg-[var(--accent-tint)] border-[var(--accent-border)]",
  critical: "text-[#ea6d79] bg-[rgba(185,28,48,0.16)] border-[rgba(224,90,104,0.35)]",
  success: "text-[#6ec99d] bg-[rgba(82,183,136,0.12)] border-[rgba(82,183,136,0.28)]",
};

export function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = "default",
  meta,
}: MetricCardProps) {
  return (
    <article className="flex flex-col justify-between rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 transition-colors hover:border-[var(--border-default)]">
      <div className="flex items-start justify-between gap-3">
        <p className="text-xs font-medium uppercase tracking-wider text-[var(--text-muted)]">
          {title}
        </p>
        <div
          className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-md border ${ACCENT_STYLES[accent]}`}
          aria-hidden="true"
        >
          <Icon className="h-4 w-4" />
        </div>
      </div>

      <div className="mt-4 flex items-baseline justify-between gap-2">
        <p className="font-mono text-2xl font-semibold tracking-tight text-[var(--text-primary)] tabular-nums">
          {typeof value === "number" ? value.toLocaleString() : value}
        </p>
        {meta ? (
          <span className="font-mono text-xs text-[var(--text-muted)] tabular-nums">
            {meta}
          </span>
        ) : null}
      </div>

      {subtitle ? (
        <p className="mt-2 text-xs text-[var(--text-secondary)]">{subtitle}</p>
      ) : null}
    </article>
  );
}
