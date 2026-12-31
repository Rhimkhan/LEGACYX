interface ProgressBarProps {
  value: number;
  label?: string;
  tone?: "burgundy" | "success" | "high";
  showValue?: boolean;
}

const TONE_CLASSES: Record<NonNullable<ProgressBarProps["tone"]>, string> = {
  burgundy: "bg-[var(--accent-crimson)]",
  success: "bg-[#52b788]",
  high: "bg-[#e08d52]",
};

export function ProgressBar({
  value,
  label,
  tone = "burgundy",
  showValue = true,
}: ProgressBarProps) {
  const clamped = Math.max(0, Math.min(100, value));

  return (
    <div className="w-full">
      {label || showValue ? (
        <div className="mb-1.5 flex items-center justify-between gap-2 text-xs">
          {label ? (
            <span className="text-[var(--text-secondary)]">{label}</span>
          ) : (
            <span />
          )}
          {showValue ? (
            <span className="font-mono text-[var(--text-primary)] tabular-nums">
              {clamped}%
            </span>
          ) : null}
        </div>
      ) : null}
      <div
        role="progressbar"
        aria-label={label ?? "Progress"}
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
        className="h-2 w-full overflow-hidden rounded-full bg-[var(--bg-elevated)]"
      >
        <div
          className={`h-full rounded-full transition-[width] duration-300 ${TONE_CLASSES[tone]}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
