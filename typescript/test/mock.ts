/**
 * A very small stand-in for the platform's REST and live API, for offline tests.
 * It does no geometry: a build "succeeds" unless a feature has `mockError`.
 */
import { createHash } from "node:crypto";
import { createServer, type IncomingMessage } from "node:http";
import type { AddressInfo } from "node:net";
import type { Duplex } from "node:stream";

export const TOKEN = "cad_mock-token";

interface MockProject {
  id: string;
  name: string;
  version: number;
  history: any[];
  redo: any[];
}

const view = (p: MockProject) => ({
  id: p.id, name: p.name, version: p.version, url: `https://example.invalid/p/${p.id}`, updated_at: 0, thumbnail: null,
});

const stateOf = (p: MockProject, running: boolean) => {
  const doc = p.history.at(-1);
  const features = doc.features.map((f: any) => ({
    id: f.id, status: f.mockError ? "error" : "ok", ms: 1,
    error: f.mockError ? { code: "mock", message: f.mockError } : null,
  }));
  return {
    project: { id: p.id, name: p.name }, version: p.version, doc,
    build: { ok: features.every((f: any) => f.status === "ok"), features, props: { solids: features.length ? 1 : 0 },
      ...(running ? { status: "running", progress: { index: 1, total: 2, feature: null, name: null } } : {}),
    },
    can_undo: p.history.length > 1, can_redo: p.redo.length > 0,
  };
};

function apply(p: MockProject, operations: any[]): void {
  const doc = structuredClone(p.history.at(-1));
  for (const op of operations) {
    const ids: string[] = doc.features.map((f: any) => f.id);
    if (op.op === "set_parameters") {
      const values = new Map(doc.parameters.map((x: any) => [x.name, x]));
      for (const x of op.parameters) values.set(x.name, x);
      doc.parameters = [...values.values()];
    } else if (op.op === "add_features") {
      doc.features.splice(op.after ? ids.indexOf(op.after) + 1 : ids.length, 0, ...op.features);
    } else if (op.op === "update_feature" || op.op === "delete_features") {
      const wanted: string[] = op.op === "update_feature" ? [op.id] : op.ids;
      if (wanted.some((id) => !ids.includes(id))) throw new Error(ids.join(", "));
      if (op.op === "update_feature") Object.assign(doc.features[ids.indexOf(op.id)], op.changes);
      else doc.features = doc.features.filter((f: any) => !wanted.includes(f.id));
    }
  }
  p.history.push(doc);
  p.redo = [];
  p.version++;
}

/** One server-to-client WebSocket text frame (short messages only). */
function frame(text: string): Buffer {
  const data = Buffer.from(text);
  const head = data.length < 126 ? [0x81, data.length] : [0x81, 126, data.length >> 8, data.length & 255];
  return Buffer.concat([Buffer.from(head), data]);
}

export async function startMock() {
  const projects = new Map<string, MockProject>();
  const sockets = new Set<Duplex>();
  const control = {
    rateLimitNext: 0, longReport: false, busy: 0, requests: [] as string[],
    running: 0, // tool answers that still say "running"
    restarting: 0, // calls a restarting server does not run
    cutByRestart: 0, // calls cut off half way
    calls: [] as Array<{ name: string; args: any }>,
  };
  let count = 0;
  let url = "";
  const sessions = new Map<string, any>();
  const uploads: string[] = [];
  let imports = 0;

  const tool = (name: string, args: any): any => {
    const p = projects.get(args.project_id);
    if (!p) throw new Error("not_found");
    control.calls.push({ name, args });
    if (["find", "add", "calculate", "check_model", "make"].includes(name)) {
      if (control.running > 0) return control.running--, { status: "running", queue_position: 1 };
      return { ok: true, tool: name };
    }
    if (name === "upload_file") return { upload_url: `${url}/api/upload/once` };
    if (name === "import_file") {
      return ++imports % 2
        ? { status: "running" }
        : { status: "done", features: [{ id: "imp1", type: "imported", sha256: "0".repeat(64) }], parameters: [], report: {} };
    }
    if (name === "start_work") {
      if ([...sessions.values()].some((s) => s.part === args.part)) throw new Error("part_taken");
      const id = `w_${sessions.size + 1}`;
      sessions.set(id, args);
      return { session_id: id };
    }
    if (!sessions.has(args.session_id)) throw new Error("invalid");
    if (name === "finish_work") return void sessions.delete(args.session_id), {};
    if (name === "apply_changes") apply(p, args.ops);
    else if (name === "undo") {
      p.history.pop();
      p.version++;
    }
    return { version: p.version };
  };

  const server = createServer(async (request, response) => {
    let raw = "";
    for await (const chunk of request) raw += chunk;
    if (request.url === "/api/upload/once") { // the address itself is the permission
      if (request.headers.authorization) return void response.writeHead(400).end();
      uploads.push(raw);
      response.writeHead(201);
      return void response.end(JSON.stringify({ file_id: "f".repeat(64) }));
    }
    const body = raw ? JSON.parse(raw) : {};
    const url_ = new URL(request.url ?? "/", "http://mock");
    control.requests.push(`${request.method} ${request.url}`);

    const reply = (status: number, value: unknown, headers: Record<string, string> = {}) => {
      response.writeHead(status, headers);
      response.end(Buffer.isBuffer(value) ? value : JSON.stringify(value));
    };
    const fail = (status: number, code: string, message: string, hint = "") => reply(status, { error: { code, message, hint } });

    if (request.headers.authorization !== `Bearer ${TOKEN}`) return fail(401, "unauthorized", "unknown or revoked token");
    if (url_.pathname === "/mcp" && (control.restarting > 0 || control.cutByRestart > 0)) {
      const notRun = control.restarting > 0;
      if (notRun) control.restarting--;
      else control.cutByRestart--;
      const message = notRun ? "the server is restarting; this call was not run and nothing is lost" : "the server restarted while this call was running";
      const text = JSON.stringify({ error: { code: "server_restarting", message, hint: "wait" } });
      return reply(200, { jsonrpc: "2.0", id: body.id, result: { content: [{ type: "text", text }], isError: true } });
    }
    if (url_.pathname !== "/mcp" && request.method !== "GET" && control.restarting > 0) {
      control.restarting--;
      return reply(503, { error: { code: "server_restarting", message: "not run", hint: "wait" } }, { "retry-after": "20" });
    }
    if (control.rateLimitNext > 0) {
      control.rateLimitNext--;
      return reply(429, { error: { code: "rate_limited", message: "slow down" } }, { "retry-after": "0.05" });
    }
    if (url_.pathname === "/mcp") {
      let result: unknown;
      try {
        result = { structuredContent: tool(body.params.name, body.params.arguments), isError: false };
      } catch (error) {
        const text = JSON.stringify({ error: { code: (error as Error).message, message: "refused", hint: "mock" } });
        result = { content: [{ type: "text", text }], isError: true };
      }
      return reply(200, { jsonrpc: "2.0", id: body.id, result });
    }
    const [, , , id, action, format, tail] = url_.pathname.split("/"); // /api/projects/<id>/<action>
    if (!id) {
      if (request.method === "GET") return reply(200, { projects: [...projects.values()].map(view) });
      const project = { id: `p_${++count}`, name: body.name, version: 1, redo: [], history: [{ schema: 1, units: "mm", parameters: [], features: [] }] };
      projects.set(project.id, project);
      return reply(200, { project: view(project) });
    }
    const p = projects.get(id);
    if (!p) return fail(404, "not_found", "no such project");
    if (!action) {
      if (request.method === "DELETE") return void (projects.delete(id), reply(200, { ok: true }));
      if (request.method === "PATCH") p.name = body.name;
      return reply(200, { project: view(p) });
    }
    if (control.busy > 0 && ["geometry", "render", "export"].includes(action)) {
      control.busy--;
      return reply(202, { build: "running", version: p.version }, { "retry-after": "0.05" });
    }
    if (action === "ops") {
      if (body.base_version !== undefined && body.base_version !== p.version) return fail(409, "version_conflict", "the project changed");
      try {
        apply(p, body.ops);
      } catch (error) {
        return fail(400, "invalid", "no such feature", `features: ${(error as Error).message}`);
      }
    } else if (action === "undo" || action === "redo") {
      const [from, to] = action === "undo" ? [p.history, p.redo] : [p.redo, p.history];
      to.push(from.pop());
      p.version++;
    } else if (action === "geometry") {
      return reply(200, { faces: [], edges: [] });
    } else if (action === "render") {
      return reply(200, Buffer.from("\x89PNGmock", "latin1"), { "content-type": "image/png" });
    } else if (action === "export") {
      const report = { ok: true };
      const headers: Record<string, string> = { "x-version": String(p.version) };
      if (tail === "report") return reply(200, report, headers);
      if (!control.longReport) headers["x-export-report"] = JSON.stringify(report);
      // A hostile file name must not escape the target folder.
      headers["content-disposition"] = `attachment; filename*=UTF-8''..%2F${encodeURIComponent(p.name)}.${format}`;
      return reply(200, Buffer.from("ISO-10303-21;\nmock\n"), headers);
    } else if (action !== "state") {
      return fail(404, "not_found", "no such path");
    }
    const running = control.busy > 0;
    if (running) control.busy--;
    return reply(200, stateOf(p, running));
  });

  server.on("upgrade", (request: IncomingMessage, socket: Duplex) => {
    if (request.headers.authorization !== `Bearer ${TOKEN}`) return void socket.end("HTTP/1.1 401 Unauthorized\r\n\r\n");
    const accept = createHash("sha1").update(`${request.headers["sec-websocket-key"]}258EAFA5-E914-47DA-95CA-C5AB0DC85B11`).digest("base64");
    sockets.add(socket);
    socket.write(`HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: ${accept}\r\n\r\n`);
    socket.write(frame(JSON.stringify({ type: "state", version: 1 })));
    socket.write(frame(JSON.stringify({ type: "building", version: 2 })));
    socket.write(Buffer.from([0x88, 0x02, 0x03, 0xe8])); // close, normal
    socket.on("data", () => socket.end());
    socket.on("error", () => {});
  });

  await new Promise<void>((done) => server.listen(0, "127.0.0.1", done));
  url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  return {
    url,
    uploads,
    sessions,
    control,
    async stop() {
      for (const socket of sockets) socket.destroy();
      server.closeAllConnections();
      await new Promise((done) => server.close(done));
    },
  };
}
