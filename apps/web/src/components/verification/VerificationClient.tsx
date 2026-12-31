"use client";

import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import type { BehaviorComparison, TestSuiteSummary } from "@/types/legacyx";

interface VerificationClientProps {
  suites: TestSuiteSummary[];
  diffs: BehaviorComparison[];
}

export function VerificationClient({ suites, diffs }: VerificationClientProps) {
  const [selectedDiffId, setSelectedDiffId] = useState<string>(
    diffs.find((d) => d.diffStatus === "regression")?.id ?? diffs[0]?.id ?? "",
  );
  const selectedDiff = diffs.find((d) => d.id === selectedDiffId) ?? diffs[0];

  const totalPassed = suites.reduce((s, t) => s + t.passed, 0);
  const totalFailed = suites.reduce((s, t) => s + t.failed, 0);
  const totalSkipped = suites.reduce((s, t) => s + t.skipped, 0);
  const avgCoverage = Math.round(
    suites.reduce((s, t) => s + t.coveragePct, 0) / Math.max(1, suites.length),
  );

  return (
    <div className="space-y-6">
      {/* Execution Summary */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Passed (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#6ec99d] tabular-nums">
            {totalPassed}
          </p>
        </div>
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Failed (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[#ea6d79] tabular-nums">
            {totalFailed}
          </p>
        </div>
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Skipped (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--text-secondary)] tabular-nums">
            {totalSkipped}
          </p>
        </div>
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
          <p className="text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            Avg Coverage (Sample)
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold text-[var(--text-primary)] tabular-nums">
            {avgCoverage}%
          </p>
        </div>
      </div>

      {/* Sandbox Suites Table */}
      <section className="overflow-hidden rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)]">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--border-subtle)] px-5 py-4">
          <div>
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              Test Suites (Sample Sandbox Runs)
            </h2>
            <p className="mt-0.5 text-xs text-[var(--text-muted)]">
              All untrusted test execution must occur inside network-isolated containers.
            </p>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] px-2.5 py-1 font-mono text-[11px] text-[var(--text-secondary)]">
            <ShieldCheck className="h-3.5 w-3.5 text-[#6ec99d]" aria-hidden="true" />
            --network=none
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[720px] text-left text-xs">
            <thead className="border-b border-[var(--border-subtle)] bg-[var(--bg-canvas)] text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              <tr>
                <th className="px-5 py-3 font-semibold">Suite</th>
                <th className="px-4 py-3 font-semibold">Runtime</th>
                <th className="px-4 py-3 font-semibold text-right">Pass / Fail / Skip</th>
                <th className="px-4 py-3 font-semibold w-40">Coverage</th>
                <th className="px-4 py-3 font-semibold text-right">Duration</th>
                <th className="px-5 py-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {suites.map((suite) => (
                <tr key={suite.id} className="hover:bg-[var(--bg-elevated)]">
                  <td className="px-5 py-3">
                    <p className="font-mono font-medium text-[var(--text-primary)]">
                      {suite.suiteName}
                    </p>
                    <p className="mt-0.5 text-[11px] text-[var(--text-muted)]">
                      {suite.repository}
                    </p>
                  </td>
                  <td className="px-4 py-3 text-[var(--text-secondary)]">
                    {suite.runtime}
                  </td>
                  <td className="px-4 py-3 text-right font-mono tabular-nums">
                    <span className="text-[#6ec99d]">{suite.passed}</span>
                    <span className="text-[var(--text-muted)]"> / </span>
                    <span className={suite.failed > 0 ? "text-[#ea6d79]" : "text-[var(--text-secondary)]"}>
                      {suite.failed}
                    </span>
                    <span className="text-[var(--text-muted)]"> / </span>
                    <span className="text-[var(--text-muted)]">{suite.skipped}</span>
                  </td>
                  <td className="px-4 py-3">
                    <ProgressBar
                      value={Math.round(suite.coveragePct)}
                      tone={suite.coveragePct >= 80 ? "success" : "burgundy"}
                    />
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-[var(--text-secondary)] tabular-nums">
                    {suite.durationSec.toFixed(1)}s
                  </td>
                  <td className="px-5 py-3">
                    <RiskBadge variant={suite.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Differential Behavior Comparison */}
      <section className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] xl:col-span-5">
          <div className="border-b border-[var(--border-subtle)] px-5 py-4">
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              Legacy vs. Modern Comparisons (Sample)
            </h2>
          </div>
          <ul className="divide-y divide-[var(--border-subtle)]">
            {diffs.map((diff) => {
              const active = diff.id === selectedDiff?.id;
              return (
                <li key={diff.id}>
                  <button
                    type="button"
                    onClick={() => setSelectedDiffId(diff.id)}
                    aria-pressed={active}
                    className={`flex w-full items-start justify-between gap-3 px-5 py-3.5 text-left transition-colors ${
                      active
                        ? "bg-[var(--accent-tint)]"
                        : "hover:bg-[var(--bg-elevated)]"
                    }`}
                  >
                    <div className="min-w-0">
                      <p className="truncate font-mono text-xs font-medium text-[var(--text-primary)]">
                        {diff.endpointOrUnit}
                      </p>
                      <p className="mt-1 text-[11px] text-[var(--text-muted)]">
                        {diff.repository}
                      </p>
                    </div>
                    <RiskBadge variant={diff.diffStatus} />
                  </button>
                </li>
              );
            })}
          </ul>
        </div>

        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5 xl:col-span-7">
          {selectedDiff ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                    Behavior Diff Inspector (Sample)
                  </p>
                  <h3 className="mt-1 font-mono text-sm font-semibold text-[var(--text-primary)]">
                    {selectedDiff.endpointOrUnit}
                  </h3>
                </div>
                <RiskBadge variant={selectedDiff.diffStatus} />
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="overflow-hidden rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)]">
                  <div className="border-b border-[var(--border-subtle)] px-3 py-2 text-[11px] font-medium text-[var(--text-muted)]">
                    Legacy Snapshot Output
                  </div>
                  <pre className="overflow-x-auto p-3 font-mono text-xs text-[var(--text-secondary)]">
                    <code>{selectedDiff.legacyOutput}</code>
                  </pre>
                </div>

                <div className="overflow-hidden rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)]">
                  <div className="border-b border-[var(--border-subtle)] px-3 py-2 text-[11px] font-medium text-[var(--text-muted)]">
                    Modernized Snapshot Output
                  </div>
                  <pre className="overflow-x-auto p-3 font-mono text-xs text-[var(--text-primary)]">
                    <code>{selectedDiff.modernOutput}</code>
                  </pre>
                </div>
              </div>

              <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] p-3 text-xs leading-relaxed text-[var(--text-secondary)]">
                <span className="font-semibold text-[var(--text-primary)]">
                  Verification Note:{" "}
                </span>
                {selectedDiff.notes}
              </div>
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}
