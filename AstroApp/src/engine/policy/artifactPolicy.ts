/**
 * Artifact Policy Layer (Crystallization Phase 02).
 *
 * RELAXED mode (default): WARN on mismatch, ERROR only for fatal WASM failure.
 * STRICT mode (release): mismatches throw before engine execution.
 */

export type ArtifactSeverity = "INFO" | "WARN" | "ERROR";

export class ArtifactPolicyViolation extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ArtifactPolicyViolation";
  }
}

export type ArtifactIssue = {
  id: string;
  severity: ArtifactSeverity;
  module: "WASM" | "STATE" | "MANIFEST";
  message: string;
  expected?: string;
  actual?: string;
  timestamp: number;
};

export type ArtifactPolicyMode = "RELAXED" | "STRICT";

export type ArtifactPolicyState = {
  mode: ArtifactPolicyMode;
  issues: ArtifactIssue[];
  lastChecked: number | null;
};

type PolicyListener = () => void;

const artifactPolicyState: ArtifactPolicyState = {
  mode: "RELAXED",
  issues: [],
  lastChecked: null,
};

const listeners = new Set<PolicyListener>();

function newIssueId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `issue-${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
}

function notifyListeners(): void {
  for (const listener of listeners) {
    listener();
  }
}

function logIssue(issue: ArtifactIssue): void {
  const prefix = `[artifact-policy][${issue.module}][${issue.severity}]`;
  const detail =
    issue.expected !== undefined || issue.actual !== undefined
      ? ` expected=${issue.expected ?? "—"} actual=${issue.actual ?? "—"}`
      : "";
  if (issue.severity === "ERROR") {
    console.error(`${prefix} ${issue.message}${detail}`);
  } else if (issue.severity === "WARN") {
    console.warn(`${prefix} ${issue.message}${detail}`);
  } else {
    console.info(`${prefix} ${issue.message}${detail}`);
  }
}

export function recordArtifactIssue(issue: ArtifactIssue): void {
  artifactPolicyState.issues.push(issue);
  logIssue(issue);
  if (artifactPolicyState.mode === "STRICT" && issue.severity !== "INFO") {
    const detail =
      issue.expected !== undefined || issue.actual !== undefined
        ? ` expected=${issue.expected ?? "—"} actual=${issue.actual ?? "—"}`
        : "";
    throw new ArtifactPolicyViolation(`[${issue.module}] ${issue.message}${detail}`);
  }
  notifyListeners();
}

export function warnArtifact(
  module: ArtifactIssue["module"],
  message: string,
  expected?: string,
  actual?: string,
): void {
  recordArtifactIssue({
    id: newIssueId(),
    severity: "WARN",
    module,
    message,
    expected,
    actual,
    timestamp: Date.now(),
  });
}

export function errorArtifact(
  module: ArtifactIssue["module"],
  message: string,
  expected?: string,
  actual?: string,
): void {
  recordArtifactIssue({
    id: newIssueId(),
    severity: "ERROR",
    module,
    message,
    expected,
    actual,
    timestamp: Date.now(),
  });
}

export function infoArtifact(
  module: ArtifactIssue["module"],
  message: string,
  expected?: string,
  actual?: string,
): void {
  recordArtifactIssue({
    id: newIssueId(),
    severity: "INFO",
    module,
    message,
    expected,
    actual,
    timestamp: Date.now(),
  });
}

export function markArtifactPolicyChecked(): void {
  artifactPolicyState.lastChecked = Date.now();
  notifyListeners();
}

export function getArtifactPolicyState(): ArtifactPolicyState {
  return artifactPolicyState;
}

export function getArtifactPolicyIssues(severity?: ArtifactSeverity): ArtifactIssue[] {
  if (!severity) {
    return [...artifactPolicyState.issues];
  }
  return artifactPolicyState.issues.filter((issue) => issue.severity === severity);
}

export function subscribeArtifactPolicy(listener: PolicyListener): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

export function isStrictArtifactPolicy(): boolean {
  return artifactPolicyState.mode === "STRICT";
}

export function setArtifactPolicyMode(mode: ArtifactPolicyMode): void {
  artifactPolicyState.mode = mode;
  notifyListeners();
}

export function resetArtifactPolicyForTests(): void {
  artifactPolicyState.mode = "RELAXED";
  artifactPolicyState.issues = [];
  artifactPolicyState.lastChecked = null;
  notifyListeners();
}
