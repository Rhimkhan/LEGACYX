"use client";

import { useState } from "react";
import { Download, FileCheck2, FileText } from "lucide-react";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import type { ModernizationReport } from "@/types/legacyx";

interface ReportsClientProps {
  reports: ModernizationReport[];
}

export function ReportsClient({ reports }: ReportsClientProps) {
  const [selectedId, setSelectedId] = useState<string>(reports[0]?.id ?? "");
  const selected = reports.find((r) => r.id === selectedId) ?? reports[0];

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      {/* Report List */}
      <div className="space-y-3 xl:col-span-7">
        {reports.map((report) => {
          const isSelected = report.id === selected?.id;
          return (
            <button
              key={report.id}
              type="button"
              onClick={() => setSelectedId(report.id)}
              aria-pressed={isSelected}
              className={`w-full rounded-lg border p-5 text-left transition-colors ${
                isSelected
                  ? "border-[var(--accent-border)] bg-[var(--bg-elevated)]"
                  : "border-[var(--border-subtle)] bg-[var(--bg-surface)] hover:border-[var(--border-default)]"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="flex items-start gap-3">
                  <div
                    aria-hidden="true"
                    className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[var(--text-secondary)]"
                  >
                    <FileText className="h-4 w-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-semibold text-[var(--text-primary)]">
                      {report.title}
                    </h2>
                    <p className="mt-0.5 font-mono text-[11px] text-[var(--text-muted)]">
                      {report.repository} · {report.generatedAt}
                    </p>
                  </div>
                </div>
                <RiskBadge variant={report.approvalState} />
              </div>

              <p className="mt-3 text-xs leading-relaxed text-[var(--text-secondary)]">
                {report.summary}
              </p>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3">
                <div className="flex flex-wrap gap-1.5">
                  {report.complianceTags.map((tag) => (
                    <span
                      key={tag}
                      className="rounded border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2 py-0.5 font-mono text-[10px] text-[var(--text-secondary)]"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
                <span className="font-mono text-xs text-[var(--text-muted)] tabular-nums">
                  Risk: {report.riskScoreBefore} → {report.riskScoreProjected}
                </span>
              </div>
            </button>
          );
        })}
      </div>

      {/* Report Detail Panel */}
      <aside aria-label="Report dossier preview" className="xl:col-span-5">
        {selected ? (
          <div className="sticky top-22 space-y-5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                  Evidence Dossier Preview (Sample)
                </p>
                <h3 className="mt-1 text-base font-semibold text-[var(--text-primary)]">
                  {selected.title}
                </h3>
              </div>
              <FileCheck2
                className="h-5 w-5 shrink-0 text-[#e07a88]"
                aria-hidden="true"
              />
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                  Baseline Risk
                </p>
                <p className="mt-1 font-mono text-lg font-semibold text-[#ea6d79] tabular-nums">
                  {selected.riskScoreBefore}
                </p>
              </div>
              <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
                <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                  Projected Risk
                </p>
                <p className="mt-1 font-mono text-lg font-semibold text-[#6ec99d] tabular-nums">
                  {selected.riskScoreProjected}
                </p>
              </div>
            </div>

            <ProgressBar
              label="Sample Evidence Citation Coverage"
              value={Math.round(selected.evidenceCoveragePct)}
              tone="burgundy"
            />

            <dl className="space-y-2 border-t border-[var(--border-subtle)] pt-4 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-[var(--text-muted)]">Target Stack</dt>
                <dd className="font-mono text-[var(--text-secondary)]">
                  {selected.targetStack}
                </dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-[var(--text-muted)]">Phase</dt>
                <dd className="text-[var(--text-secondary)]">{selected.phase}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-[var(--text-muted)]">Approval Gate</dt>
                <dd>
                  <RiskBadge variant={selected.approvalState} />
                </dd>
              </div>
            </dl>

            <div className="border-t border-[var(--border-subtle)] pt-4">
              <p className="mb-2 text-xs font-medium text-[var(--text-secondary)]">
                Export Formats (Backend Generator Pending)
              </p>
              <div className="flex flex-wrap gap-2">
                {selected.formats.map((format) => (
                  <button
                    key={format}
                    type="button"
                    disabled
                    title="Report export engine is not connected yet."
                    className="inline-flex cursor-not-allowed items-center gap-1.5 rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-1.5 text-xs font-medium text-[var(--text-muted)]"
                  >
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    Export {format}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ) : null}
      </aside>
    </div>
  );
}
