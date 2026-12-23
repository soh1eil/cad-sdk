/** A number, or an expression of parameters such as "width/2". */
export type Value = number | string;

export interface Project {
  id: string;
  name: string;
  version: number;
  /** Page where a signed-in person watches the part. */
  url: string;
  updated_at: number;
  /** Path of a small picture, or null while there is no solid. */
  thumbnail: string | null;
}

export interface Problem {
  code: string;
  message: string;
  hint?: string;
}

export interface FeatureStatus {
  id: string;
  status: "ok" | "error" | "suppressed" | "skipped";
  ms: number;
  error: Problem | null;
}

export interface Props {
  volume_mm3: number;
  area_mm2: number;
  bbox: { min: number[]; max: number[]; size: number[] };
  solids: number;
  faces: number;
  edges: number;
  center_of_mass: number[];
  valid: boolean;
}

export interface Parameter {
  name: string;
  value: Value;
  label?: string;
}

/** One feature of the document; the fields depend on `type` (see the server's guide). */
export interface Feature {
  id?: string;
  type: string;
  name?: string;
  suppressed?: boolean;
  [field: string]: unknown;
}

export interface CadDocument {
  schema: 1;
  units: "mm";
  parameters: Parameter[];
  features: Feature[];
}

export interface State {
  project: { id: string; name: string };
  version: number;
  doc: CadDocument;
  build: {
    ok: boolean;
    features: FeatureStatus[];
    props: Props | null;
    /** Set when the build as a whole failed (timeout, crash, memory). */
    error?: Problem;
    /** "running": still building. Not a failure; the rest describes the last completed build. */
    status?: "done" | "running";
    built_version?: number | null;
    progress?: { index: number; total: number; feature: string | null; name: string | null };
  };
  can_undo: boolean;
  can_redo: boolean;
}

export type Op =
  | { op: "set_parameters"; parameters: Parameter[] }
  | { op: "delete_parameters"; names: string[] }
  | { op: "add_features"; features: Feature[]; after?: string }
  | { op: "update_feature"; id: string; changes: Record<string, unknown> }
  | { op: "delete_features"; ids: string[] }
  | { op: "move_feature"; id: string; after: string | null }
  | { op: "set_document"; doc: CadDocument };

export type View = "iso" | "front" | "top" | "right" | "back" | "left" | "bottom";

export interface RenderOptions {
  width?: number;
  height?: number;
  /** Point to put in the centre; give at most one of target, face, edge. */
  target?: [number, number, number];
  /** Centre on the faces of a selector, e.g. { side: "+Z" }. */
  face?: Record<string, unknown>;
  /** Centre on the edges of a selector, e.g. { feature: "holes" }. */
  edge?: Record<string, unknown>;
  /** Magnification over the fit-all scale, 0.1 to 50. */
  zoom?: number;
  /** Cuts away the half facing the viewer (the other one with flip). */
  section?: { plane: "XY" | "XZ" | "YZ"; offset?: number; flip?: boolean };
}

export type ExportFormat = "step" | "stl" | "3mf" | "glb" | "brep" | "dxf" | "svg" | "json" | "solidworks";

export interface Geometry {
  faces: Array<{ id: number; type: string; area: number; center: number[]; normal: number[] | null; axis?: number[]; radius?: number; feature?: string }>;
  edges: Array<{ id: number; type: string; length: number; center: number[]; axis?: number[]; radius?: number; faces: number[]; features: string[] }>;
}

/** What `importFile` read from a STEP file. */
export interface Imported {
  fileId: string;
  mode: "exact" | "rebuild";
  features: Feature[];
  parameters: Parameter[];
  /** For "rebuild", `bodies` says per body what is editable. */
  report: {
    bodies?: Array<{ status: string; editable_faces: number; faces: number; editable_face_share: number; [field: string]: unknown }>;
    [field: string]: unknown;
  };
}

export interface Export {
  filename: string;
  mime: string;
  data: Uint8Array;
  /** Validation of the written file; `ok: false` means it must not be trusted. */
  report: { ok?: boolean; [field: string]: unknown };
  version: number;
}

export interface Author {
  kind: "agent" | "user";
  name: string;
}

export type LiveEvent =
  | { type: "building"; version: number; by: Author }
  | (State & { type: "state"; by: Author })
  | { type: "activity"; agent: string; tool: string; summary: string; at: number }
  | { type: "presence"; agents: Array<{ name: string; last_seen: number }> };

export interface CalculationCheck {
  name: string;
  /** False both for a failed check and for one that did not run: read `status`. */
  ok: boolean;
  value: number | null;
  limit: number | null;
  safety_factor: number | null;
  /** "not_checked" when the check did not run; `reason` says why. */
  status?: string;
  reason?: string;
}

/** What `calculate` answers (the fields a caller has to read). */
export interface Calculation {
  /** The calculator ran. It does NOT mean that the part passed: read `verdict`. */
  ok: boolean;
  /** "incomplete" is not a pass. */
  verdict: "pass" | "fail" | "incomplete";
  not_checked: string[];
  checks: CalculationCheck[];
  failed_checks: number;
  results: Record<string, unknown>;
  warnings: string[];
  assumptions: string[];
  unconfirmed: string[];
}

/** What `checkModel` answers for the model check. */
export interface CheckReport {
  /** "PARTIAL" means something was not checked: not a pass. */
  verdict: "PASS" | "PARTIAL" | "FAIL";
  summary: string;
  checked: string[];
  not_checked: string[];
  assertions: Array<{ assertion: string; ok: boolean }>;
  problems: { total: number; offset: number; items: Array<{ severity: string; code: string; message: string }> };
}
