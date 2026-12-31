import type { Metadata } from "next";
import { SecurityAnalysisClient } from "@/components/security/SecurityAnalysisClient";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";
import { SAMPLE_FINDINGS } from "@/data/sampleData";

export const metadata: Metadata = {
  title: "Security Analysis",
};

export default function SecurityPage() {
  return (
    <div className="space-y-6">
      <SampleDataBanner context="Findings and placeholder CVE IDs shown below are synthetic UI samples. No real vulnerability scan has been performed." />
      <SecurityAnalysisClient findings={SAMPLE_FINDINGS} />
    </div>
  );
}
