import type { Metadata } from "next";
import { ArchitectureGraphClient } from "@/components/architecture/ArchitectureGraphClient";
import { SampleDataBanner } from "@/components/ui/SampleDataBanner";
import { SAMPLE_ARCH_EDGES, SAMPLE_ARCH_NODES } from "@/data/sampleData";

export const metadata: Metadata = {
  title: "Architecture Graph",
};

export default function ArchitecturePage() {
  return (
    <div className="space-y-6">
      <SampleDataBanner context="This dependency topology uses illustrative sample modules and edges. Real Tree-sitter AST parsing and Neo4j graph queries will populate this view once code-intelligence services are connected." />
      <ArchitectureGraphClient
        nodes={SAMPLE_ARCH_NODES}
        edges={SAMPLE_ARCH_EDGES}
      />
    </div>
  );
}
