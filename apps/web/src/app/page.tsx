import Link from "next/link";
import {
  AlertOctagon,
  ArrowRight,
  FileCode2,
  FlaskConical,
  FolderGit2,
  Gauge,
  ShieldAlert,
} from "lucide-react";
import { ActivityPanel } from "@/components/dashboard/ActivityPanel";
import { RepositoryCard } from "@/components/repositories/RepositoryCard";
import { MetricCard } from "@/components/ui/MetricCard";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";
import {
  SAMPLE_ACTIVITY,
  SAMPLE_DASHBOARD_METRICS,
  SAMPLE_REPOSITORIES,
  SAMPLE_TEST_SUITES,
} from "@/data/sampleData";

export default function DashboardPage() {
  const m = SAMPLE_DASHBOARD_METRICS;
  const totalTests = m.testsPassed + m.testsFailed + m.testsSkipped;
  const passRate = totalTests > 0 ? Math.round((m.testsPassed / totalTests) * 100) : 0;

  return (
    <div className="space-y-6">
      <SampleDataBanner />

      {/* Primary KPI Grid */}
      <section aria-label="Key platform metrics">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            title="Connected Repositories"
            value={m.connectedRepositories}
            icon={FolderGit2}
            subtitle="Sample multi-stack enterprise portfolio"
            meta="Preview"
          />
          <MetricCard
            title="Files Analyzed"
            value={m.totalFilesAnalyzed}
            icon={FileCode2}
            subtitle="Across Java, Python, and JS sample repos"
            meta="254k LOC"
          />
          <MetricCard
            title="Security Findings"
            value={m.totalSecurityFindings}
            icon={ShieldAlert}
            accent="burgundy"
            subtitle="SAST, SCA, secrets, and quality rules"
          />
          <MetricCard
            title="Critical Risks"
            value={m.criticalRisks}
            icon={AlertOctagon}
            accent="critical"
            subtitle="Require remediation before PR approval"
          />
        </div>
      </section>

      {/* Progress & Test Execution Row */}
      <section
        aria-label="Modernization progress and test execution summary"
        className="grid grid-cols-1 gap-4 lg:grid-cols-2"
      >
        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-[var(--text-primary)]">
                Modernization Progress
              </h2>
              <p className="mt-1 text-xs text-[var(--text-muted)]">
                Average wave completion across sample portfolio
              </p>
            </div>
            <div className="flex h-8 w-8 items-center justify-center rounded-md border border-[var(--accent-border)] bg-[var(--accent-tint)] text-[#e07a88]">
              <Gauge className="h-4 w-4" aria-hidden="true" />
            </div>
          </div>

          <div className="mt-5">
            <ProgressBar
              label="Portfolio Average"
              value={m.averageModernizationProgress}
              tone="burgundy"
            />
          </div>

          <div className="mt-5 space-y-3 border-t border-[var(--border-subtle)] pt-4">
            {SAMPLE_REPOSITORIES.map((repo) => (
              <div
                key={repo.id}
                className="grid grid-cols-[minmax(0,1fr)_auto_44px] items-center gap-3 text-xs"
              >
                <span className="truncate font-mono text-[var(--text-secondary)]">
                  {repo.name}
                </span>
                <RiskBadge variant={repo.riskLevel} />
                <span className="text-right font-mono text-[var(--text-primary)] tabular-nums">
                  {repo.modernizationProgress}%
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-[var(--text-primary)]">
                Test Execution Summary
              </h2>
              <p className="mt-1 text-xs text-[var(--text-muted)]">
                Simulated isolated sandbox characterization suites
              </p>
            </div>
            <div className="flex h-8 w-8 items-center justify-center rounded-md border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)]">
              <FlaskConical className="h-4 w-4" aria-hidden="true" />
            </div>
          </div>

          <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                Passed
              </p>
              <p className="mt-1 font-mono text-lg font-semibold text-[#6ec99d] tabular-nums">
                {m.testsPassed}
              </p>
            </div>
            <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                Failed
              </p>
              <p className="mt-1 font-mono text-lg font-semibold text-[#ea6d79] tabular-nums">
                {m.testsFailed}
              </p>
            </div>
            <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                Skipped
              </p>
              <p className="mt-1 font-mono text-lg font-semibold text-[var(--text-secondary)] tabular-nums">
                {m.testsSkipped}
              </p>
            </div>
            <div className="rounded-md border border-[var(--border-subtle)] bg-[var(--bg-canvas)] p-3">
              <p className="text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
                Coverage
              </p>
              <p className="mt-1 font-mono text-lg font-semibold text-[var(--text-primary)] tabular-nums">
                {m.testCoveragePct}%
              </p>
            </div>
          </div>

          <div className="mt-5">
            <ProgressBar
              label={`Overall Pass Rate (${totalTests} total sample cases)`}
              value={passRate}
              tone="success"
            />
          </div>

          <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3 text-xs">
            <span className="text-[var(--text-muted)]">
              {SAMPLE_TEST_SUITES.length} sample suites · Network disabled by policy
            </span>
            <Link
              href="/verification"
              className="inline-flex items-center gap-1 font-medium text-[#e07a88] hover:text-[#ea96a2]"
            >
              Inspect suites
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>
      </section>

      {/* Activity + Connected Repositories */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-5">
          <ActivityPanel events={SAMPLE_ACTIVITY} />
        </div>

        <section
          aria-label="Sample repositories"
          className="space-y-4 xl:col-span-7"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              Connected Repositories (Sample)
            </h2>
            <Link
              href="/repositories"
              className="inline-flex items-center gap-1 text-xs font-medium text-[#e07a88] hover:text-[#ea96a2]"
            >
              Explore all
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {SAMPLE_REPOSITORIES.map((repo) => (
              <RepositoryCard key={repo.id} repository={repo} />
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
