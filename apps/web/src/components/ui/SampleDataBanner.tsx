import { Info } from "lucide-react";

interface SampleDataBannerProps {
  context?: string;
}

export function SampleDataBanner({
  context = "All metrics, findings, graphs, and test summaries shown below are static sample data for UI review only. No live backend API, GitHub repository, scanner, or sandbox is connected yet.",
}: SampleDataBannerProps) {
  return (
    <div
      role="note"
      className="flex items-start gap-3 rounded-lg border border-[var(--accent-border)] bg-[var(--accent-tint)] px-4 py-3 text-xs text-[var(--text-secondary)]"
    >
      <Info
        className="mt-0.5 h-4 w-4 shrink-0 text-[#e07a88]"
        aria-hidden="true"
      />
      <p className="leading-relaxed">
        <span className="font-semibold text-[var(--text-primary)]">
          Sample Preview Mode:
        </span>{" "}
        {context}
      </p>
    </div>
  );
}
