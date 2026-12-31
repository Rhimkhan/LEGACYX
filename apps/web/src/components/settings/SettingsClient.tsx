"use client";

import { useState } from "react";
import { GitBranch, KeyRound, Shield } from "lucide-react";

interface PolicyToggleProps {
  id: string;
  title: string;
  description: string;
  checked: boolean;
  onChange: (next: boolean) => void;
  locked?: boolean;
}

function PolicyToggle({
  id,
  title,
  description,
  checked,
  onChange,
  locked = false,
}: PolicyToggleProps) {
  return (
    <div className="flex items-start justify-between gap-4 py-4">
      <div>
        <label
          htmlFor={id}
          className="text-sm font-medium text-[var(--text-primary)]"
        >
          {title}
        </label>
        <p className="mt-1 text-xs leading-relaxed text-[var(--text-muted)]">
          {description}
        </p>
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        disabled={locked}
        onClick={() => onChange(!checked)}
        className={`relative mt-0.5 inline-flex h-6 w-11 shrink-0 items-center rounded-full border transition-colors ${
          checked
            ? "border-[var(--accent-border)] bg-[var(--accent-burgundy)]"
            : "border-[var(--border-default)] bg-[var(--bg-canvas)]"
        } ${locked ? "cursor-not-allowed opacity-70" : "cursor-pointer"}`}
      >
        <span
          aria-hidden="true"
          className={`inline-block h-4 w-4 rounded-full bg-white transition-transform ${
            checked ? "translate-x-5" : "translate-x-1"
          }`}
        />
      </button>
    </div>
  );
}

export function SettingsClient() {
  const [redactSecrets, setRedactSecrets] = useState(true);
  const [requireDualReview, setRequireDualReview] = useState(true);
  const [localLlmOnly, setLocalLlmOnly] = useState(false);

  return (
    <div className="space-y-6">
      {/* Governance & Approval Gates */}
      <section className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
        <div className="flex items-center gap-2.5 border-b border-[var(--border-subtle)] pb-4">
          <Shield className="h-4 w-4 text-[#e07a88]" aria-hidden="true" />
          <div>
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              Security & Approval Policies (UI Preview)
            </h2>
            <p className="text-xs text-[var(--text-muted)]">
              Local preview controls only — changes are not persisted until the backend API is wired.
            </p>
          </div>
        </div>

        <div className="divide-y divide-[var(--border-subtle)]">
          <PolicyToggle
            id="policy-human-pr"
            title="Mandatory Human Approval Before PR Creation"
            description="Platform hard-gate: GitHub Pull Requests cannot be opened or merged autonomously. Locked ON by core policy."
            checked={true}
            locked={true}
            onChange={() => {}}
          />
          <PolicyToggle
            id="policy-redact"
            title="Pre-Index Secret Redaction (Gitleaks)"
            description="Scrub detected tokens and credentials before chunking, vector embedding, or sending code context to any LLM."
            checked={redactSecrets}
            onChange={setRedactSecrets}
          />
          <PolicyToggle
            id="policy-dual"
            title="Separation of Duties (Dual Reviewer Mode)"
            description="Require a second authorized reviewer to approve transformation PRs in regulated environments."
            checked={requireDualReview}
            onChange={setRequireDualReview}
          />
          <PolicyToggle
            id="policy-local-llm"
            title="Air-Gapped / VPC Model Routing Only"
            description="Restrict inference exclusively to self-hosted VPC or local Ollama endpoints (zero external API egress)."
            checked={localLlmOnly}
            onChange={setLocalLlmOnly}
          />
        </div>
      </section>

      {/* Integrations & Sandbox Defaults */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-center gap-2.5 border-b border-[var(--border-subtle)] pb-4">
            <GitBranch className="h-4 w-4 text-[var(--text-secondary)]" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              GitHub App Integration
            </h2>
          </div>

          <dl className="mt-4 space-y-3 text-xs">
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">Connection Status</dt>
              <dd className="rounded border border-[var(--accent-border)] bg-[var(--accent-tint)] px-2 py-0.5 text-[11px] font-medium text-[#e68e9a]">
                Not Connected
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">Authentication Model</dt>
              <dd className="font-mono text-[var(--text-secondary)]">
                GitHub App Installation Token
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">Webhook Verification</dt>
              <dd className="font-mono text-[var(--text-secondary)]">
                HMAC-SHA256 (Planned)
              </dd>
            </div>
          </dl>

          <button
            type="button"
            disabled
            className="mt-5 w-full cursor-not-allowed rounded-md border border-[var(--border-default)] bg-[var(--bg-elevated)] px-3 py-2 text-xs font-medium text-[var(--text-muted)]"
          >
            Connect GitHub App (Backend Pending)
          </button>
        </section>

        <section className="rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-5">
          <div className="flex items-center gap-2.5 border-b border-[var(--border-subtle)] pb-4">
            <KeyRound className="h-4 w-4 text-[var(--text-secondary)]" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-[var(--text-primary)]">
              Sandbox Execution Defaults (Read-Only)
            </h2>
          </div>

          <dl className="mt-4 space-y-3 text-xs">
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">Network Mode</dt>
              <dd className="font-mono text-[var(--text-primary)]">none (isolated)</dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">CPU / Memory Quota</dt>
              <dd className="font-mono text-[var(--text-primary)]">2.0 vCPU / 2 GB RAM</dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">Execution Timeout</dt>
              <dd className="font-mono text-[var(--text-primary)]">300 seconds</dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--text-muted)]">Secret Injection</dt>
              <dd className="font-mono text-[#6ec99d]">Disabled (zero secrets)</dd>
            </div>
          </dl>

          <p className="mt-5 text-[11px] leading-relaxed text-[var(--text-muted)]">
            No API keys or credentials are stored in frontend code. Provider secrets will be managed server-side via environment/KMS configuration.
          </p>
        </section>
      </div>
    </div>
  );
}
