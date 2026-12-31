import type { Metadata } from "next";
import { VerificationClient } from "@/components/verification/VerificationClient";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";
import { SAMPLE_BEHAVIOR_DIFFS, SAMPLE_TEST_SUITES } from "@/data/sampleData";

export const metadata: Metadata = {
  title: "Testing & Verification",
};

export default function VerificationPage() {
  return (
    <div className="space-y-6">
      <SampleDataBanner context="Test suite counts and legacy-vs-modern behavior diffs are static sample fixtures. Actual dual-container sandbox execution will be wired in the verification phase." />
      <VerificationClient
        suites={SAMPLE_TEST_SUITES}
        diffs={SAMPLE_BEHAVIOR_DIFFS}
      />
    </div>
  );
}
