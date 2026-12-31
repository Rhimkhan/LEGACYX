import type {
  DiffStatus,
  RiskLevel,
  VerificationStatus,
} from "@/types/legacyx";

export type BadgeVariant =
  | RiskLevel
  | VerificationStatus
  | DiffStatus
  | "approved"
  | "pending_review"
  | "draft"
  | "open"
  | "triaged"
  | "remediated";

interface RiskBadgeProps {
  variant: BadgeVariant;
  label?: string;
  className?: string;
}

const VARIANT_STYLES: Record<BadgeVariant, { label: string; classes: string; dot: string }> = {
  critical: {
    label: "Critical",
    classes: "bg-[rgba(185,28,48,0.16)] text-[#ea6d79] border-[rgba(224,90,104,0.38)]",
    dot: "bg-[#e05a68]",
  },
  high: {
    label: "High",
    classes: "bg-[rgba(224,141,82,0.13)] text-[#e8a16b] border-[rgba(224,141,82,0.32)]",
    dot: "bg-[#e08d52]",
  },
  medium: {
    label: "Medium",
    classes: "bg-[rgba(214,182,86,0.12)] text-[#dec371] border-[rgba(214,182,86,0.3)]",
    dot: "bg-[#d6b656]",
  },
  low: {
    label: "Low",
    classes: "bg-[rgba(154,163,178,0.11)] text-[#b4bcc9] border-[rgba(154,163,178,0.28)]",
    dot: "bg-[#9aa3b2]",
  },
  passed: {
    label: "Passed",
    classes: "bg-[rgba(82,183,136,0.12)] text-[#6ec99d] border-[rgba(82,183,136,0.3)]",
    dot: "bg-[#52b788]",
  },
  match: {
    label: "Match",
    classes: "bg-[rgba(82,183,136,0.12)] text-[#6ec99d] border-[rgba(82,183,136,0.3)]",
    dot: "bg-[#52b788]",
  },
  approved: {
    label: "Approved",
    classes: "bg-[rgba(82,183,136,0.12)] text-[#6ec99d] border-[rgba(82,183,136,0.3)]",
    dot: "bg-[#52b788]",
  },
  remediated: {
    label: "Remediated",
    classes: "bg-[rgba(82,183,136,0.12)] text-[#6ec99d] border-[rgba(82,183,136,0.3)]",
    dot: "bg-[#52b788]",
  },
  failed: {
    label: "Failed",
    classes: "bg-[rgba(185,28,48,0.16)] text-[#ea6d79] border-[rgba(224,90,104,0.38)]",
    dot: "bg-[#e05a68]",
  },
  regression: {
    label: "Regression",
    classes: "bg-[rgba(185,28,48,0.16)] text-[#ea6d79] border-[rgba(224,90,104,0.38)]",
    dot: "bg-[#e05a68]",
  },
  open: {
    label: "Open",
    classes: "bg-[rgba(127,29,46,0.2)] text-[#e48692] border-[rgba(194,59,79,0.38)]",
    dot: "bg-[#c23b4f]",
  },
  triaged: {
    label: "Triaged",
    classes: "bg-[rgba(214,182,86,0.12)] text-[#dec371] border-[rgba(214,182,86,0.3)]",
    dot: "bg-[#d6b656]",
  },
  pending_review: {
    label: "Pending Review",
    classes: "bg-[rgba(224,141,82,0.13)] text-[#e8a16b] border-[rgba(224,141,82,0.32)]",
    dot: "bg-[#e08d52]",
  },
  pending: {
    label: "Pending",
    classes: "bg-[rgba(154,163,178,0.11)] text-[#b4bcc9] border-[rgba(154,163,178,0.28)]",
    dot: "bg-[#9aa3b2]",
  },
  skipped: {
    label: "Skipped",
    classes: "bg-[rgba(154,163,178,0.11)] text-[#b4bcc9] border-[rgba(154,163,178,0.28)]",
    dot: "bg-[#9aa3b2]",
  },
  unverified: {
    label: "Unverified",
    classes: "bg-[rgba(214,182,86,0.12)] text-[#dec371] border-[rgba(214,182,86,0.3)]",
    dot: "bg-[#d6b656]",
  },
  draft: {
    label: "Draft",
    classes: "bg-[rgba(154,163,178,0.11)] text-[#b4bcc9] border-[rgba(154,163,178,0.28)]",
    dot: "bg-[#9aa3b2]",
  },
};

export function RiskBadge({ variant, label, className = "" }: RiskBadgeProps) {
  const style = VARIANT_STYLES[variant];
  const displayLabel = label ?? style.label;

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-xs font-medium tracking-wide whitespace-nowrap ${style.classes} ${className}`}
    >
      <span
        aria-hidden="true"
        className={`h-1.5 w-1.5 rounded-full ${style.dot}`}
      />
      {displayLabel}
    </span>
  );
}
