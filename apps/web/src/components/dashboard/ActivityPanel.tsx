import {
  FileText,
  FlaskConical,
  GitPullRequest,
  ScanSearch,
  ShieldAlert,
  Workflow,
  type LucideIcon,
} from "lucide-react";
import type { ActivityEvent } from "@/types/legacyx";

interface ActivityPanelProps {
  events: ActivityEvent[];
  title?: string;
}

const EVENT_ICONS: Record<ActivityEvent["type"], LucideIcon> = {
  scan: ScanSearch,
  security: ShieldAlert,
  plan: Workflow,
  verification: FlaskConical,
  report: FileText,
  approval: GitPullRequest,
};

export function ActivityPanel({
  events,
  title = "Recent Activity (Sample)",
}: ActivityPanelProps) {
  return (
    <section
      aria-label={title}
      className="flex flex-col rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)]"
    >
      <div className="flex items-center justify-between border-b border-[var(--border-subtle)] px-5 py-4">
        <h2 className="text-sm font-semibold text-[var(--text-primary)]">
          {title}
        </h2>
        <span className="text-[11px] font-medium uppercase tracking-wider text-[var(--text-muted)]">
          Preview Feed
        </span>
      </div>

      <ul className="divide-y divide-[var(--border-subtle)]">
        {events.map((event) => {
          const Icon = EVENT_ICONS[event.type];
          return (
            <li key={event.id} className="flex gap-3.5 px-5 py-4">
              <div
                aria-hidden="true"
                className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)]"
              >
                <Icon className="h-4 w-4" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <p className="text-sm font-medium text-[var(--text-primary)]">
                    {event.title}
                  </p>
                  <span className="font-mono text-[11px] text-[var(--text-muted)]">
                    {event.timestamp}
                  </span>
                </div>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                  {event.description}
                </p>
                <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-[var(--text-muted)]">
                  <span className="font-mono text-[var(--text-secondary)]">
                    {event.repository}
                  </span>
                  <span aria-hidden="true">·</span>
                  <span>{event.actor}</span>
                </div>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
