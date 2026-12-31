import { FolderGit2, GitBranch, ShieldAlert } from "lucide-react";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import type { RepositoryItem } from "@/types/legacyx";

interface RepositoryCardProps {
  repository: RepositoryItem;
  selected?: boolean;
  onSelect?: (repo: RepositoryItem) => void;
}

export function RepositoryCard({
  repository,
  selected = false,
  onSelect,
}: RepositoryCardProps) {
  const cardClasses = `flex h-full w-full flex-col rounded-lg border p-5 text-left transition-colors ${
    selected
      ? "border-[var(--accent-border)] bg-[var(--bg-elevated)]"
      : "border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:border-[var(--border-default)] hover:bg-[var(--bg-elevated)]/60"
  }`;

  const content = (
    <>
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <div
            aria-hidden="true"
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[var(--text-secondary)]"
          >
            <FolderGit2 className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <h3 className="truncate font-mono text-sm font-semibold text-[var(--text-primary)]">
              {repository.name}
            </h3>
            <p className="truncate text-xs text-[var(--text-muted)]">
              {repository.organization}
            </p>
          </div>
        </div>
        <RiskBadge variant={repository.riskLevel} />
      </div>

      <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-[var(--text-secondary)]">
        {repository.summary}
      </p>

      <div className="mt-4 grid grid-cols-2 gap-3 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)]/70 p-3 text-xs">
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
            Files
          </p>
          <p className="mt-0.5 font-mono font-medium text-[var(--text-primary)] tabular-nums">
            {repository.filesAnalyzed.toLocaleString()}
          </p>
        </div>
        <div>
          <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
            Findings
          </p>
          <p className="mt-0.5 inline-flex items-center gap-1 font-mono font-medium text-[var(--text-primary)] tabular-nums">
            <ShieldAlert
              className="h-3 w-3 text-[#e07a88]"
              aria-hidden="true"
            />
            {repository.securityFindings}
          </p>
        </div>
        <div className="col-span-2">
          <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
            Stack Transition
          </p>
          <p className="mt-0.5 truncate text-[var(--text-secondary)]">
            {repository.language} → {repository.targetStack}
          </p>
        </div>
      </div>

      <div className="mt-4 pt-1">
        <ProgressBar
          label="Modernization Progress"
          value={repository.modernizationProgress}
          tone={repository.modernizationProgress >= 80 ? "success" : "burgundy"}
        />
      </div>

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3 text-[11px] text-[var(--text-muted)]">
        <span className="inline-flex items-center gap-1.5 font-mono">
          <GitBranch className="h-3 w-3" aria-hidden="true" />
          {repository.branch} · {repository.commitSha}
        </span>
        <span>{repository.lastAnalyzed}</span>
      </div>
    </>
  );

  if (onSelect) {
    return (
      <button
        type="button"
        onClick={() => onSelect(repository)}
        aria-pressed={selected}
        className={cardClasses}
      >
        {content}
      </button>
    );
  }

  return <article className={cardClasses}>{content}</article>;
}
