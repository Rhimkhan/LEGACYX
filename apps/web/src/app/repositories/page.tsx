import type { Metadata } from "next";
import { RepositoryExplorerClient } from "@/components/repositories/RepositoryExplorerClient";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";
import { SAMPLE_REPOSITORIES } from "@/data/sampleData";

export const metadata: Metadata = {
  title: "Repository Explorer",
};

export default function RepositoriesPage() {
  return (
    <div className="space-y-6">
      <SampleDataBanner context="Displayed repositories are static sample entries representing target enterprise stacks. GitHub App cloning and live repository indexing will connect in a later phase." />
      <RepositoryExplorerClient repositories={SAMPLE_REPOSITORIES} />
    </div>
  );
}
