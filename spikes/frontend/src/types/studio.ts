export type StudioSection =
  | "projects"
  | "concept"
  | "roles"
  | "animation"
  | "qc"
  | "export";

export type ThemeMode = "dark" | "light";
export type PreviewBackground = "checker" | "light" | "dark";

// 6 Orthogonal Role Statuses (Never collapse into one enum)
export type ApprovalStatus = "unreviewed" | "needs_review" | "approved" | "rejected";
export type LockStatus = "unlocked" | "locked";
export type JobStatus = "idle" | "queued" | "running" | "failed" | "canceled";
export type QCStatus = "not_run" | "passed" | "warning" | "blocking_error" | "stale";

export interface RoleStatusModel {
  approval: ApprovalStatus;
  lock: LockStatus;
  lockReason?: string;
  job: JobStatus;
  qc: QCStatus;
  revision: number;
  isDirty: boolean;
  exported: boolean;
}

export interface CanvasLayer {
  id: string;
  name: string;
  semanticTag: "functional" | "decorative";
  src: string;
  x: number;
  y: number;
  scaleX: number;
  scaleY: number;
  rotation: number;
  opacity: number; // 0..1
  visible: boolean;
  locked: boolean;
}

export interface Hotspot {
  x: number; // integer 0..47
  y: number; // integer 0..47
}

export interface CursorRoleItem {
  id: string;
  labelVi: string;
  geometryHint: string;
  hotspot: Hotspot;
  layers: CanvasLayer[];
  status: RoleStatusModel;
  dataSource: "fixture_png" | "user_import";
}

export interface MotionParams {
  preset: "orbit" | "sway" | "floating" | "pulse";
  amplitudePx: number;
  speedMultiplier: number;
  phaseOffsetDeg: number;
}
