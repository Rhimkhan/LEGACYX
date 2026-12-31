"use client";

import { useMemo, useState } from "react";
import { FileCode2, Search } from "lucide-react";
import { RiskBadge } from "@/components/ui/RiskBadge";
import type { FindingCategory, RiskLevel, SecurityFinding } from "@/types/legacyx";

interface SecurityAnalysisClientProps {
  findings: SecurityFinding[];
}

export function SecurityAnalysisClient({ findings }: SecurityAnalysisClientProps) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<"all" | FindingCategory>("all");
  const [severity, setSeverity] = useState<"all" | RiskLevel>("all");
  const [selectedId, setSelectedId] = useState<string>(findings[0]?.id ?? "");

  const counts = useMemo(
    () => ({
      critical: findings.filter((f) => f.severity === "critical").length,
      high: findings.filter((f) => f.severity === "high").length,
      medium: findings.filter((f) => f.severity === "medium").length,
      low: findings.filter((f) => f.severity === "low").length,
    }),
    [findings],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return findings.filter((f) => {
      const catOk = category === "all" || f.category === category;
      const sevOk = severity === "all" || f.severity === severity;
      const qOk =
        !q ||
        f.title.toLowerCase().includes(q) ||
        f.ruleId.toLowerCase().includes(q) ||
        f.filePath.toLowerCase().includes(q) ||
        f.repository.toLowerCase().includes(q);
      return catOk && sevOk && qOk;
    });
  }, [findings, query, category, severity]);

  const selected = filtered.find((f) => f.id === selectedId) ?? filtered[0] ?? null;

  return (
    <div className="space-y-6">
      {/* Severity Summary */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Critical (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#ea6d79] tabular-nums">
            {counts.critical}
          </p>
        </div>
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            High (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#e8a16b] tabular-nums">
            {counts.high}
          </p>
        </div>
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Medium (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#dec371] tabular-nums">
            {counts.medium}
          </p>
        </div>
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Low (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--text-secondary)] tabular-nums">
            {counts.low}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col gap-3 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4 lg:flex-row lg:items-center lg:justify-between">
        <label className="relative flex-1 lg:max-w-sm">
          <span className="sr-only">Search findings</span>
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search rule ID, file, or title..."
            className="w-full rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)] py-2 pl-9 pr-3 text-sm text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent-crimson)] focus:outline-none"
          />
        </label>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by category">
            {(["all", "SAST", "SCA", "Secrets", "Quality"] as const).map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                aria-pressed={category === cat}
                className={`rounded-md border px-2.5 py-1 text-xs font-medium transition-colors ${
                  category === cat
                    ? "border-[var(--accent-border)] bg-[var(--accent-tint)] text-[var(--text-primary)]"
                    : "border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:border-[var(--border-default)]"
                }`}
              >
                {cat === "all" ? "All Types" : cat}
              </button>
            ))}
          </div>

          <label className="flex items-center gap-2 text-xs text-[var(--text-muted)]">
            <span className="sr-only">Severity filter</span>
            <select
              value={severity}
              onChange={(e) => setSeverity(e.target.value as "all" | RiskLevel)}
              className="rounded-md border border-[var(--border-default)] bg-[var(--bg-canvas)] px-2.5 py-1.5 text-xs text-[var(--text-primary)] focus:border-[var(--accent-crimson)] focus:outline-none"
            >
              <option value="all">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </label>
        </div>
      </div>

      {/* Findings Table + Evidence Drawer */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="overflow-hidden rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] xl:col-span-8">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[660px] text-left text-xs">
              <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                <tr>
                  <th className="px-4 py-3 font-semibold">Finding</th>
                  <th className="px-3 py-3 font-semibold">Category</th>
                  <th className="px-3 py-3 font-semibold">Tool</th>
                  <th className="px-3 py-3 font-semibold">Severity</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border-subtle)]">
                {filtered.length === 0 ? (
                  <tr>
                    <td
                      colSpan={5}
                      className="px-4 py-8 text-center text-sm text-[var(--text-muted)]"
                    >
                      No sample findings match your filters.
                    </td>
                  </tr>
                ) : (
                  filtered.map((finding) => {
                    const active = finding.id === selected?.id;
                    return (
                      <tr
                        key={finding.id}
                        onClick={() => setSelectedId(finding.id)}
                        className={`cursor-pointer transition-colors ${
                          active
                            ? "bg-[var(--accent-tint)]"
                            : "hover:bg-[var(--bg-elevated)]"
                        }`}
                      >
                        <td className="px-4 py-3">
                          <p className="font-medium text-[var(--text-primary)]">
                            {finding.title}
                          </p>
                          <p className="mt-0.5 font-mono text-[11px] text-[var(--text-muted)]">
                            {finding.repository} · {finding.ruleId}
                          </p>
                        </td>
                        <td className="px-3 py-3 font-mono text-[var(--text-secondary)]">
                          {finding.category}
                        </td>
                        <td className="px-3 py-3 text-[var(--text-secondary)]">
                          {finding.tool}
                        </td>
                        <td className="px-3 py-3">
                          <RiskBadge variant={finding.severity} />
                        </td>
                        <td className="px-4 py-3">
                          <RiskBadge variant={finding.status} />
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>

        <aside
          aria-label="Finding evidence preview"
          className="xl:col-span-4"
        >
          {selected ? (
            <div className="sticky top-22 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
              <div className="flex items-start justify-between gap-2">
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Evidence Citation (Sample)
                </p>
                <RiskBadge variant={selected.severity} />
              </div>

              <h2 className="mt-2 text-sm font-semibold text-[var(--text-primary)]">
                {selected.title}
              </h2>

              <dl className="mt-4 space-y-2 text-xs">
                <div className="flex justify-between gap-2">
                  <dt className="text-[var(--text-muted)]">Rule / Advisory</dt>
                  <dd className="font-mono text-[var(--text-primary)]">{selected.ruleId}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[var(--text-muted)]">Scanner Source</dt>
                  <dd className="text-[var(--text-secondary)]">{selected.tool} (SARIF)</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-[var(--text-muted)]">Repository</dt>
                  <dd className="font-mono text-[var(--text-secondary)]">{selected.repository}</dd>
                </div>
              </dl>

              <div className="mt-4 overflow-hidden rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)]">
                <div className="flex items-center gap-2 border-b border-[var(--border-subtle)] px-3 py-2 text-[11px] text-[var(--text-muted)]">
                  <FileCode2 className="h-3.5 w-3.5" aria-hidden="true" />
                  <span className="truncate font-mono">
                    {selected.filePath}:{selected.lineStart}–{selected.lineEnd}
                  </span>
                </div>
                <pre className="overflow-x-auto p-3 font-mono text-[11px] leading-relaxed text-[var(--text-secondary)]">
                  <code>{selected.evidenceSnippet}</code>
                </pre>
              </div>

              <p className="mt-4 text-[11px] leading-relaxed text-[var(--text-muted)]">
                Note: Placeholder CVE identifiers and sample snippets are shown for layout review only. Real Semgrep, Trivy, and Gitleaks runs will execute inside isolated sandboxes.
              </p>
            </div>
          ) : null}
        </aside>
      </div>
    </div>
  );
}
