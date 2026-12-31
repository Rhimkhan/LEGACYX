"use client";

import { useMemo, useState } from "react";
import { GitBranch, Layers, Search, ShieldAlert } from "lucide-react";
import { RepositoryCard } from "@/components/repositories/RepositoryCard";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import type { RepositoryItem, RiskLevel } from "@/types/legacyx";

interface RepositoryExplorerClientProps {
  repositories: RepositoryItem[];
}

export function RepositoryExplorerClient({
  repositories,
}: RepositoryExplorerClientProps) {
  const [query, setQuery] = useState("");
  const [riskFilter, setRiskFilter] = useState<"all" | RiskLevel>("all");
  const [selectedId, setSelectedId] = useState<string>(repositories[0]?.id ?? "");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return repositories.filter((repo) => {
      const matchesRisk = riskFilter === "all" || repo.riskLevel === riskFilter;
      const matchesQuery =
        !q ||
        repo.name.toLowerCase().includes(q) ||
        repo.organization.toLowerCase().includes(q) ||
        repo.language.toLowerCase().includes(q) ||
        repo.targetStack.toLowerCase().includes(q);
      return matchesRisk && matchesQuery;
    });
  }, [repositories, query, riskFilter]);

  const selected =
    filtered.find((r) => r.id === selectedId) ?? filtered[0] ?? null;

  return (
    <div className="space-y-6">
      {/* Toolbar */}
      <div className="flex flex-col gap-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 sm:flex-row sm:items-center sm:justify-between">
        <label className="relative flex-1 sm:max-w-md">
          <span className="sr-only">Search repositories</span>
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by repository, org, or stack..."
            className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)] py-2 pl-9 pr-3 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent-crimson)] focus:outline-none"
          />
        </label>

        <div
          role="group"
          aria-label="Filter by risk level"
          className="flex flex-wrap items-center gap-1.5"
        >
          {(["all", "critical", "high", "medium", "low"] as const).map(
            (level) => {
              const active = riskFilter === level;
              return (
                <button
                  key={level}
                  type="button"
                  onClick={() => setRiskFilter(level)}
                  aria-pressed={active}
                  className={`rounded-md border px-2.5 py-1 text-xs font-medium capitalize transition-colors ${
                    active
                      ? "border-[var(--accent-border)] bg-[var(--accent-tint)] text-[var(--text-primary)]"
                      : "border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:border-[var(--border-default)]"
                  }`}
                >
                  {level}
                </button>
              );
            },
          )}
        </div>
      </div>

      {/* Main Split View */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-8">
          {filtered.length === 0 ? (
            <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-10 text-center text-sm text-[var(--text-muted)]">
              No sample repositories match your current filter.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {filtered.map((repo) => (
                <RepositoryCard
                  key={repo.id}
                  repository={repo}
                  selected={selected?.id === repo.id}
                  onSelect={(item) => setSelectedId(item.id)}
                />
              ))}
            </div>
          )}
        </div>

        <aside
          aria-label="Selected repository details"
          className="xl:col-span-4"
        >
          {selected ? (
            <div className="sticky top-22 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                    Repository Snapshot (Sample)
                  </p>
                  <h2 className="mt-1 truncate font-mono text-base font-semibold text-[var(--text-primary)]">
                    {selected.name}
                  </h2>
                  <p className="text-xs text-[var(--text-muted)]">
                    {selected.organization}
                  </p>
                </div>
                <RiskBadge variant={selected.riskLevel} />
              </div>

              <p className="mt-4 text-xs leading-relaxed text-[var(--text-secondary)]">
                {selected.summary}
              </p>

              <dl className="mt-5 grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                  <dt className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                    Pinned Ref
                  </dt>
                  <dd className="mt-1 inline-flex items-center gap-1 font-mono text-[var(--text-primary)]">
                    <GitBranch className="h-3 w-3" aria-hidden="true" />
                    {selected.commitSha}
                  </dd>
                </div>
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                  <dt className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                    Risk Score
                  </dt>
                  <dd className="mt-1 font-mono font-semibold text-[var(--text-primary)] tabular-nums">
                    {selected.riskScore} / 100
                  </dd>
                </div>
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                  <dt className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                    Lines of Code
                  </dt>
                  <dd className="mt-1 inline-flex items-center gap-1 font-mono text-[var(--text-primary)] tabular-nums">
                    <Layers className="h-3 w-3" aria-hidden="true" />
                    {selected.linesOfCode.toLocaleString()}
                  </dd>
                </div>
                <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                  <dt className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                    Findings
                  </dt>
                  <dd className="mt-1 inline-flex items-center gap-1 font-mono text-[var(--text-primary)] tabular-nums">
                    <ShieldAlert
                      className="h-3 w-3 text-[#e07a88]"
                      aria-hidden="true"
                    />
                    {selected.securityFindings} ({selected.criticalCount} crit)
                  </dd>
                </div>
              </dl>

              <div className="mt-5">
                <ProgressBar
                  label="Modernization Readiness"
                  value={selected.modernizationProgress}
                  tone={selected.modernizationProgress >= 80 ? "success" : "burgundy"}
                />
              </div>

              <div className="mt-5 border-t border-[var(--border-subtle)] pt-4">
                <p className="text-[11px] font-medium text-[var(--text-secondary)]">
                  Target Migration Track
                </p>
                <p className="mt-1 font-mono text-xs text-[var(--text-muted)]">
                  {selected.language} → {selected.targetStack}
                </p>
                <button
                  type="button"
                  disabled
                  title="GitHub App and backend analysis API are not connected yet."
                  className="mt-4 w-full cursor-not-allowed rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2 text-xs font-medium text-[var(--text-muted)]"
                >
                  Trigger Analysis (Backend Required)
                </button>
              </div>
            </div>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
