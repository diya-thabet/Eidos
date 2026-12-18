import type { components } from "./api-types";

type Schemas = components["schemas"];
export type Repo = Schemas["RepoOut"];
export type NewRepo = Pick<Schemas["RepoCreate"], "name" | "url" | "default_branch">;
export type Snapshot = Schemas["SnapshotOut"];
export type RepoStatus = Schemas["RepoStatus"];
export type Overview = Schemas["AnalysisOverview"];
export type HealthScore = Schemas["HealthScoreOut"];
export type SnapshotDiff = Schemas["SnapshotDiffResponse"];
export type SourceFile = Schemas["FileOut"];
export type SymbolDetail = Schemas["SymbolOut"];
export type Callers = Schemas["CallersResponse"];
export type DeadCode = Schemas["DeadCodeResponse"];
export type Coupling = Schemas["CouplingResponse"];
export type Dependencies = Schemas["DependencyReport"];
export type Clones = Schemas["ClonesResponse"];
export type CallCycles = Schemas["CallCycleReportOut"];
export type Hotspots = Schemas["HotspotsReport"];
export type Contributors = Schemas["ContributorsReport"];
export type Answer = Schemas["AskResponse"];
export type MeaningResults = Schemas["MeaningResults"];
export type Review = Schemas["ReviewReportOut"];
export type Document = Schemas["GeneratedDocOut"];
export type SymbolPage = Omit<Schemas["PaginatedResponse"], "items"> & { items: SymbolDetail[] };

/** The API declares the health report as a free-form object, so it cannot be generated. */
export type Finding = {
  rule_id: string;
  category: string;
  severity: string;
  file: string;
  line: number;
  message: string;
};
export type HealthReport = { findings: Finding[]; summary: Record<string, number> };

/** The API's times are UTC, and the reader is told so. */
export const when = (time: string) => `${time.slice(0, 16).replace("T", " ")} UTC`;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

/** The API explains refusals in `detail`: a sentence, or a list of field errors. */
function explain(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((item) => String(item.msg)).join(", ");
  return `The request failed (${status})`;
}

export async function api<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    method,
    headers: body ? { "content-type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  const answer: unknown = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) throw new ApiError(response.status, explain(answer, response.status));
  return answer as T;
}
