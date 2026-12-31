"use client";

import { ErrorState } from "@/components/ui/ErrorState";

interface ErrorPageProps {
  error: Error & { digest?: string };
  reset: () => void;
}

export default function ErrorPage({ error, reset }: ErrorPageProps) {
  return (
    <ErrorState
      title="Console view encountered an error"
      message={
        error.message ||
        "An unexpected rendering error occurred. Please retry."
      }
      onRetry={reset}
    />
  );
}
