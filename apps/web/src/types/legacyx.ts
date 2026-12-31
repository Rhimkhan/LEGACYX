export type RiskLevel = "critical" | "high" | "medium" | "low";

export type VerificationStatus = "passed" | "failed" | "skipped" | "pending";

export type DiffStatus = "match" | "regression" | "unverified";

export type FindingCategory = "SAST" | "SCA" | "Secrets" | "Quality";

export type RepositoryStatus = "indexed" | "scanning" | "queued" | "attention";

export interface RepositoryItem {
  id: string;
  name: string;
  organization: string;
  language: string;
  targetStack: string;
  branch: string;
  commitSha: string;
  filesAnalyzed: number;
  linesOfCode: number;
  riskLevel: RiskLevel;
  riskScore: number;
  securityFindings: number;
  criticalCount: number;
  modernizationProgress: number;
  lastAnalyzed: string;
  status: RepositoryStatus;
  summary: string;
}

export interface ActivityEvent {
  id: string;
  type: "scan" | "security" | "plan" | "verification" | "report" | "approval";
  title: string;
  description: string;
  repository: string;
  timestamp: string;
  actor: string;
}

export interface SecurityFinding {
  id: string;
  ruleId: string;
  title: string;
  category: FindingCategory;
  severity: RiskLevel;
  tool: "Semgrep" | "Trivy" | "Gitleaks" | "Ruff";
  repository: string;
  filePath: string;
  lineStart: number;
  lineEnd: number;
  cveId?: string;
  status: "open" | "triaged" | "remediated";
  evidenceSnippet: string;
}

export interface ArchitectureNode {
  id: string;
  label: string;
  layer: "gateway" | "service" | "domain" | "data" | "external";
  repository: string;
  files: number;
  fanIn: number;
  fanOut: number;
  riskLevel: RiskLevel;
  x: number;
  y: number;
  notes: string;
}

export interface ArchitectureEdge {
  from: string;
  to: string;
  kind: "calls" | "imports" | "reads_db" | "external";
}

export interface ModernizationReport {
  id: string;
  title: string;
  repository: string;
  targetStack: string;
  phase: string;
  generatedAt: string;
  evidenceCoveragePct: number;
  riskScoreBefore: number;
  riskScoreProjected: number;
  complianceTags: string[];
  approvalState: "pending_review" | "approved" | "draft";
  formats: ("JSON" | "Markdown" | "PDF")[];
  summary: string;
}

export interface TestSuiteSummary {
  id: string;
  suiteName: string;
  repository: string;
  runtime: string;
  passed: number;
  failed: number;
  skipped: number;
  coveragePct: number;
  durationSec: number;
  sandboxProfile: string;
  status: VerificationStatus;
}

export interface BehaviorComparison {
  id: string;
  endpointOrUnit: string;
  repository: string;
  legacyOutput: string;
  modernOutput: string;
  diffStatus: DiffStatus;
  notes: string;
}

export interface DashboardMetrics {
  connectedRepositories: number;
  totalFilesAnalyzed: number;
  totalSecurityFindings: number;
  criticalRisks: number;
  averageModernizationProgress: number;
  testsPassed: number;
  testsFailed: number;
  testsSkipped: number;
  testCoveragePct: number;
}
