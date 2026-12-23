/** Client for the CAD platform's REST API. No runtime dependencies; Node 22 or later. */
import { readFile, stat, writeFile } from "node:fs/promises";
import { join } from "node:path";

import type { CadDocument, Calculation, CheckReport, Export, ExportFormat, Feature, Geometry, Imported, LiveEvent, Op, Project, RenderOptions, State, Value, View } from "./types.js";

export type * from "./types.js";

export const DEFAULT_URL = "https://api.cad.soheil-dev.ir";

/** An answer other than success. `hint` says how to fix the request. */
export class CadError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly hint = "",
  ) {
    super(hint ? `${message} (${hint})` : message);
    this.name = "CadError";
  }
}

/** Builders for the operations of `applyChanges`. */
export const ops = {
  setParameters: (values: Record<string, Value>): Op => ({
    op: "set_parameters",
    parameters: Object.entries(values).map(([name, value]) => ({ name, value })),
  }),
  deleteParameters: (...names: string[]): Op => ({ op: "delete_parameters", names }),
  addFeatures: (features: Feature[], after?: string): Op => ({ op: "add_features", features, ...(after ? { after } : {}) }),
  /** Replaces only the given fields; null removes a field. */
  updateFeature: (id: string, changes: Record<string, unknown>): Op => ({ op: "update_feature", id, changes }),
  deleteFeatures: (...ids: string[]): Op => ({ op: "delete_features", ids }),
  /** `after: null` moves the feature to the start. */
  moveFeature: (id: string, after: string | null): Op => ({ op: "move_feature", id, after }),
};

async function toError(response: Response): Promise<CadError> {
  try {
    const { error } = (await response.json()) as { error: { code: string; message: string; hint?: string } };
    return new CadError(response.status, error.code, error.message, error.hint);
  } catch {
    return new CadError(response.status, "http_error", `the server answered ${response.status}`);
  }
}

/** The name from Content-Disposition, never a path. */
function fileName(disposition: string, fallback: string): string {
  const encoded = disposition.split("filename*=UTF-8''")[1];
  const name = (encoded ? decodeURIComponent(encoded) : fallback).split(/[/\\]/).pop() ?? "";
  return name && name !== "." && name !== ".." ? name : fallback;
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** How often a call that a restarting server did not run is repeated. */
const RESTART_TRIES = 6;

/** Operations for `applyChanges` that add an import result to a project. */
export const importOps = (imported: Imported): Op[] => [
  ...(imported.parameters.length ? [{ op: "set_parameters" as const, parameters: imported.parameters }] : []),
  { op: "add_features", features: imported.features },
];

/** An import result as a document of its own, for `set_document`. */
export const importDocument = (imported: Imported): CadDocument => ({
  schema: 1, units: "mm", parameters: imported.parameters, features: imported.features,
});

/**
 * Changes made through a session belong to its part: another session's part is refused
 * (`part_owned`) unless forced, and calls fail with `stopped_by_user` if the person stops
 * the agents. The plain `applyChanges` belongs to no session. A session ends on `finish`
 * or after 90 seconds without a call or a running build.
 */
export class WorkSession {
  constructor(
    private readonly client: CadClient,
    readonly projectId: string,
    readonly id: string,
  ) {}

  private async change(tool: string, args: Record<string, unknown>, force = false): Promise<State> {
    const answer = await this.client.callTool(tool, {
      project_id: this.projectId, session_id: this.id, ...args, ...(force ? { force: true } : {}),
    });
    return this.client.waitForBuild(this.projectId, Number(answer.version ?? 0));
  }

  applyChanges(operations: Op[], options: { force?: boolean } = {}): Promise<State> {
    return this.change("apply_changes", { ops: operations }, options.force);
  }
  addFeatures(features: Feature[], options: { after?: string; force?: boolean } = {}): Promise<State> {
    return this.applyChanges([ops.addFeatures(features, options.after)], options);
  }
  /** Takes back this session's own last change. */
  undo(): Promise<State> {
    return this.change("undo", {});
  }
  async finish(summary?: string): Promise<void> {
    await this.client.callTool("finish_work", { project_id: this.projectId, session_id: this.id, summary });
  }
}

/** Live events. Iterate with `for await`; ends when the server or `close()` ends the stream. */
export class EventStream implements AsyncIterable<LiveEvent> {
  private queue: LiveEvent[] = [];
  private waiting: Array<() => void> = [];
  private closed = false;

  /** @internal */
  constructor(private readonly socket: WebSocket) {
    socket.addEventListener("message", (message) => {
      this.queue.push(JSON.parse(String(message.data)) as LiveEvent);
      this.wake();
    });
    socket.addEventListener("close", () => {
      this.closed = true;
      this.wake();
    });
  }

  private wake() {
    for (const resume of this.waiting.splice(0)) resume();
  }

  /** The next event, or undefined once the stream has ended. */
  async next(): Promise<LiveEvent | undefined> {
    while (this.queue.length === 0 && !this.closed) {
      await new Promise<void>((resume) => this.waiting.push(resume));
    }
    return this.queue.shift();
  }

  async *[Symbol.asyncIterator](): AsyncIterator<LiveEvent> {
    for (let event = await this.next(); event; event = await this.next()) yield event;
  }

  close(): void {
    this.closed = true;
    this.socket.close();
    this.wake();
  }
}

export class CadClient {
  readonly baseUrl: string;
  readonly #token: string;
  /** Pause before a tool that answered "running" is called again. */
  pollIntervalMs = 3_000;
  /** Pause before repeating a call that a restarting server did not run. */
  restartWaitMs = 20_000;

  /** `token` comes from the Agents page of the site. */
  constructor(
    token: string,
    baseUrl: string = DEFAULT_URL,
    private readonly timeoutMs = 150_000,
    /** How long to keep asking while the model is still building. */
    private readonly buildTimeoutMs = 1_800_000,
  ) {
    this.#token = token;
    this.baseUrl = baseUrl.replace(/\/+$/, "");
  }

  /** Accepts the link the site shows: https://host/mcp/t/<token>. */
  static fromMcpUrl(mcpUrl: string): CadClient {
    const match = /^(.*)\/mcp\/t\/([^/]+)\/?$/.exec(mcpUrl.trim());
    if (!match?.[1] || !match[2]) throw new Error("expected a link of the form https://host/mcp/t/<token>");
    return new CadClient(match[2], match[1]);
  }

  private async send(method: string, path: string, body?: unknown): Promise<Response> {
    const deadline = Date.now() + this.buildTimeoutMs;
    for (let attempt = 0, restarts = 0; ; ) {
      const response = await fetch(this.baseUrl + path, {
        method,
        headers: {
          authorization: `Bearer ${this.#token}`,
          ...(body === undefined ? {} : { "content-type": "application/json" }),
        },
        body: body === undefined ? undefined : JSON.stringify(body),
        redirect: "error", // the API never redirects; the token must not travel
        signal: AbortSignal.timeout(this.timeoutMs),
      });
      // 202: still building. Asking again joins the running work.
      if (response.status === 202) {
        await response.arrayBuffer();
        if (Date.now() > deadline) throw new Error("still building; try again later");
        await sleep(Number(response.headers.get("retry-after") ?? 2) * 1000);
        continue;
      }
      if (response.ok) return response;
      // A refused request was not carried out, so it is safe to repeat.
      if (response.status === 429 && attempt < 3) {
        await response.arrayBuffer();
        await sleep(Math.min(Number(response.headers.get("retry-after") ?? 5), 15) * 1000);
        attempt++;
        continue;
      }
      const error = await toError(response);
      // Retry-After on this answer means the restarting server did not run the request.
      if (error.code === "server_restarting" && response.headers.has("retry-after") && restarts < RESTART_TRIES) {
        await sleep(this.restartWaitMs);
        restarts++;
        continue;
      }
      throw error;
    }
  }

  private async json<T>(method: string, path: string, body?: unknown): Promise<T> {
    return (await (await this.send(method, path, body)).json()) as T;
  }

  private path(projectId: string, suffix = ""): string {
    return `/api/projects/${encodeURIComponent(projectId)}${suffix}`;
  }

  async listProjects(): Promise<Project[]> {
    return (await this.json<{ projects: Project[] }>("GET", "/api/projects")).projects;
  }
  async createProject(name: string): Promise<Project> {
    return (await this.json<{ project: Project }>("POST", "/api/projects", { name })).project;
  }
  async getProject(projectId: string): Promise<Project> {
    return (await this.json<{ project: Project }>("GET", this.path(projectId))).project;
  }
  async renameProject(projectId: string, name: string): Promise<Project> {
    return (await this.json<{ project: Project }>("PATCH", this.path(projectId), { name })).project;
  }
  /**
   * Always rejects: an agent token cannot delete a project; only the person can, signed in
   * on the site. Nothing is sent to the server.
   * @deprecated
   */
  async deleteProject(_projectId: string): Promise<never> {
    throw new CadError(403, "delete_on_site", "an agent token cannot delete a project",
      "delete it on the site, signed in: https://cad.soheil-dev.ir");
  }

  /** The newest document with its build (waits while it is being built). */
  state(projectId: string): Promise<State> {
    return this.json("GET", this.path(projectId, "/state"));
  }

  /**
   * All operations or none, one new version, one build. With `baseVersion` it fails
   * (`version_conflict`) if someone else edited meanwhile. A failing build is still
   * saved: check `state.build.ok`.
   */
  applyChanges(projectId: string, operations: Op[], options: { baseVersion?: number } = {}): Promise<State> {
    return this.json("POST", this.path(projectId, "/ops"), { ops: operations, base_version: options.baseVersion });
  }

  /** Waits until at least `version` is built, e.g. one announced by another editor. */
  async waitForBuild(projectId: string, version = 0, timeoutMs = this.buildTimeoutMs): Promise<State> {
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const state = await this.state(projectId);
      if (state.version >= version && state.build.status !== "running" && state.build.error?.code !== "engine_unavailable") return state;
      if (Date.now() > deadline) throw new Error(`version ${version} was not built in time`);
      await sleep(1000);
    }
  }

  undo(projectId: string): Promise<State> {
    return this.json("POST", this.path(projectId, "/undo"), {});
  }
  redo(projectId: string): Promise<State> {
    return this.json("POST", this.path(projectId, "/redo"), {});
  }
  async versions(projectId: string): Promise<Array<{ version: number; by: { kind: string; name: string }; summary: string; at: number }>> {
    return (await this.json<{ versions: [] }>("GET", this.path(projectId, "/versions"))).versions;
  }
  restore(projectId: string, version: number): Promise<State> {
    return this.json("POST", this.path(projectId, "/restore"), { version });
  }

  /** Faces and edges with centres, normals, radii and the feature that made them. */
  geometry(projectId: string): Promise<Geometry> {
    return this.json("GET", this.path(projectId, "/geometry"));
  }

  /** A shaded PNG; the whole part fills it unless options say otherwise. */
  async render(projectId: string, view: View = "iso", options: RenderOptions = {}): Promise<Uint8Array> {
    const { width = 1000, height = 750, ...detail } = options;
    const query = new URLSearchParams({ view, width: String(width), height: String(height) });
    for (const [name, value] of Object.entries(detail)) {
      if (value !== undefined) query.set(name, JSON.stringify(value));
    }
    return new Uint8Array(await (await this.send("GET", this.path(projectId, `/render?${query}`))).arrayBuffer());
  }

  /** The file in memory together with its validation report. */
  async export(projectId: string, format: ExportFormat): Promise<Export> {
    const path = this.path(projectId, `/export/${encodeURIComponent(format)}`);
    for (let attempt = 0; attempt < 3; attempt++) {
      const response = await this.send("GET", path);
      const data = new Uint8Array(await response.arrayBuffer());
      const version = Number(response.headers.get("x-version"));
      const header = response.headers.get("x-export-report");
      let report: Export["report"];
      if (header) {
        report = JSON.parse(header) as Export["report"];
      } else {
        // Too long for a header.
        const full = await this.send("GET", `${path}/report`);
        report = (await full.json()) as Export["report"];
        if (Number(full.headers.get("x-version")) !== version) continue; // edited in between
      }
      return {
        filename: fileName(response.headers.get("content-disposition") ?? "", `part.${format}`),
        mime: response.headers.get("content-type") ?? "application/octet-stream",
        data,
        report,
        version,
      };
    }
    throw new CadError(409, "version_conflict", "the project kept changing while it was exported");
  }

  /** Writes the export to `target` (a file, or a directory to use the server's name). */
  async exportToFile(projectId: string, format: ExportFormat, target = "."): Promise<Export & { path: string }> {
    const result = await this.export(projectId, format);
    const isDirectory = await stat(target).then((s) => s.isDirectory(), () => false);
    const path = isDirectory ? join(target, result.filename) : target;
    await writeFile(path, result.data);
    return { ...result, path };
  }

  /**
   * Calls one of the platform's MCP tools and returns its structured answer. A tool's
   * refusal throws `CadError` with the tool's `code` and `hint`.
   */
  async callTool(name: string, args: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
    for (let restarts = 0; ; restarts++) {
      const answer = await this.json<{
        error?: { message?: string };
        result: { isError?: boolean; structuredContent?: Record<string, unknown>; content: Array<{ text: string }> };
      }>("POST", "/mcp", { jsonrpc: "2.0", id: 1, method: "tools/call", params: { name, arguments: args } });
      if (answer.error) throw new CadError(200, "rpc_error", answer.error.message ?? "the call failed");
      if (!answer.result.isError) return answer.result.structuredContent ?? {};
      const { error } = JSON.parse(answer.result.content[0]?.text ?? "{}") as { error: { code: string; message: string; hint?: string } };
      // Only a call the server says it did not run is repeated: one that was cut off half
      // way may have saved something.
      if (error.code === "server_restarting" && error.message.includes("not run") && restarts < RESTART_TRIES) {
        await sleep(this.restartWaitMs);
        continue;
      }
      throw new CadError(200, error.code, error.message, error.hint);
    }
  }

  /**
   * `callTool`, repeated with the same arguments while the answer is status "running".
   * That is not a failure: the server is still working or the call is queued, and the same
   * call joins it instead of starting it again.
   */
  async callUntilDone(name: string, args: Record<string, unknown> = {}, timeoutMs = this.buildTimeoutMs): Promise<Record<string, unknown>> {
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const answer = await this.callTool(name, args);
      if (answer.status !== "running") return answer;
      if (Date.now() > deadline) throw new Error(`${name} was not finished in time`);
      await sleep(this.pollIntervalMs);
    }
  }

  /** Searches (English or Persian) or, with `id`, describes one entry. */
  find(projectId: string, what: "part" | "calculation" | "design" = "part",
    options: { query?: string; id?: string; category?: string; size?: string; offset?: number; limit?: number } = {}): Promise<Record<string, unknown>> {
    return this.callUntilDone("find", { project_id: projectId, what, ...options });
  }

  /**
   * Adds to the model as one undoable change. The options are the tool's arguments: one part
   * (`id`, `size`, and `hole` or `at` + `axis`), one part at several `places`, or many parts
   * in `items` (read `failed_items`: the others are added even when one is refused).
   */
  add(projectId: string, what: "part" | "design" | "assembly" | "sheet" | "tube" = "part",
    options: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
    return this.callUntilDone("add", { project_id: projectId, what, ...options });
  }

  /**
   * Runs a calculator and stores it with the project; inputs may carry units ("1.5 kN").
   * Read `verdict`: "fail", or "incomplete" (not a pass: say what is in `not_checked`).
   * `ok` only says that it ran. Report `warnings` and `unconfirmed` too.
   */
  calculate(projectId: string, id: string, inputs: Record<string, unknown>,
    options: { save_as?: string } = {}): Promise<Calculation> {
    return this.callUntilDone("calculate", { project_id: projectId, id, inputs, ...options }) as Promise<unknown> as Promise<Calculation>;
  }

  /**
   * Checks the model (assertions, limits, ...). A `verdict` other than PASS is not a pass.
   * Calculations stored with the project are judged too. The answer is a `CheckReport` for
   * the model check; other kinds (`what`) have their own fields.
   */
  checkModel(projectId: string, options: Record<string, unknown> = {}): Promise<CheckReport> {
    return this.callUntilDone("check_model", { project_id: projectId, ...options }) as Promise<unknown> as Promise<CheckReport>;
  }

  /** Draws or lists from the model: "drawing", "flat_pattern", "bom", "harness" or "mould". */
  make(projectId: string, what: "drawing" | "flat_pattern" | "bom" | "harness" | "mould",
    options: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
    return this.callUntilDone("make", { project_id: projectId, what, ...options });
  }

  /**
   * Stores a STEP file (a path, or its bytes) with the project and returns its file_id.
   * The bytes go to a one-time upload address; the server takes up to 20 MB.
   */
  async uploadFile(projectId: string, source: string | Uint8Array): Promise<string> {
    const data = typeof source === "string" ? await readFile(source) : source;
    const url = String((await this.callTool("upload_file", { project_id: projectId })).upload_url);
    if (!url.startsWith(`${this.baseUrl}/`)) throw new CadError(200, "bad_upload_url", "the upload address is not on the server");
    const response = await fetch(url, {
      method: "POST",
      headers: { "content-type": "application/octet-stream" },
      body: new Uint8Array(data),
      redirect: "error",
      signal: AbortSignal.timeout(Math.max(this.timeoutMs, 300_000)),
    });
    if (!response.ok) throw await toError(response);
    return ((await response.json()) as { file_id: string }).file_id;
  }

  /**
   * Reads an uploaded STEP file, waiting until the server has finished. "exact" keeps the
   * bodies as they are; "rebuild" tries to make an editable model and reports how far it
   * got. Nothing is added to the project: use `importOps` or `importDocument`.
   */
  async importFile(projectId: string, fileId: string, mode: "exact" | "rebuild" = "exact", timeoutMs = this.buildTimeoutMs): Promise<Imported> {
    const deadline = Date.now() + timeoutMs;
    for (;;) {
      const answer = await this.callTool("import_file", { project_id: projectId, file_id: fileId, mode });
      if (answer.status === "done") {
        const { features = [], parameters = [], report = {} } = answer as unknown as Partial<Imported>;
        return { fileId, mode, features, parameters, report };
      }
      if (answer.status !== "running") throw new CadError(200, "import_failed", String(answer.error ?? answer.status));
      if (Date.now() > deadline) throw new Error("the import was not finished in time");
      await sleep(3000);
    }
  }

  /** Opens a work session; call `finish` when done. Give each of several agents its own worker and part. */
  async startWork(projectId: string, options: { worker?: string; part?: string; note?: string } = {}): Promise<WorkSession> {
    const answer = await this.callTool("start_work", { project_id: projectId, ...options });
    return new WorkSession(this, projectId, String(answer.session_id));
  }

  /**
   * Live events of a project. The first "state" is the current one. The server closes
   * the stream when the project is deleted or the token revoked.
   */
  async events(projectId: string): Promise<EventStream> {
    const url = this.baseUrl.replace(/^http/, "ws") + this.path(projectId, "/live");
    // Node's WebSocket takes headers in its second argument; the DOM types do not know that.
    const Socket = WebSocket as unknown as new (url: string, options: { headers: Record<string, string> }) => WebSocket;
    const socket = new Socket(url, { headers: { authorization: `Bearer ${this.#token}` } });
    const stream = new EventStream(socket);
    try {
      await new Promise<void>((resolve, reject) => {
        socket.addEventListener("open", () => resolve(), { once: true });
        socket.addEventListener("error", () => reject(new CadError(0, "live_failed", "could not open the live stream")), { once: true });
      });
    } catch (failure) {
      await this.getProject(projectId); // raises the real reason (bad token, no such project)
      throw failure;
    }
    return stream;
  }
}
