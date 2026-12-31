import type { Metadata } from "next";
import { ReportsClient } from "@/components/reports/ReportsClient";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";
import { SAMPLE_REPORTS } from "@/data/sampleData";

export const metadata: Metadata = {
  title: "Modernization Reports",
};

export default function ReportsPage() {
  return (
    <div className="space-y-6">
      <SampleDataBanner context="Reports listed here are sample templates illustrating planned evidence-based dossiers. Real JSON, Markdown, and PDF generation requires the backend report engine." />
      <ReportsClient reports={SAMPLE_REPORTS} />
    </div>
  );
}
