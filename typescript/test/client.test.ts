/** Offline tests against the mock in mock.ts. */
import assert from "node:assert/strict";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, afterEach, before, describe, it } from "node:test";

import { CadClient, CadError, importOps, ops, type Feature } from "../src/index.js";
import { startMock, TOKEN } from "./mock.js";

const box: Feature[] = [
  { id: "base_sk", type: "sketch", plane: "XY", entities: [{ kind: "rect", w: "w", h: 40 }] },
  { id: "base", type: "extrude", sketch: "base_sk", distance: 8 },
];

const fails = (status: number, code: string) => (error: unknown) =>
  error instanceof CadError && error.status === status && error.code === code;

describe("cadclient against the mock", { timeout: 30_000 }, () => {
  let mock: Awaited<ReturnType<typeof startMock>>;
  let folder: string;
  let client: CadClient;
  before(async () => {
    mock = await startMock();
    folder = await mkdtemp(join(tmpdir(), "cad-sdk-"));
    client = CadClient.fromMcpUrl(`${mock.url}/mcp/t/${TOKEN}`);
  });
  after(async () => {
    await mock.stop();
    await rm(folder, { recursive: true, force: true });
  });
  afterEach(() => {
    mock.control.longReport = false;
    mock.control.busy = 0;
  });

  it("parses the link and never shows the token", async () => {
    assert.equal(client.baseUrl, mock.url);
    assert.ok(!JSON.stringify(client).includes(TOKEN));
    assert.throws(() => CadClient.fromMcpUrl(`${mock.url}/mcp`));
    await assert.rejects(new CadClient("cad_wrong", mock.url).listProjects(), (e: Error) => fails(401, "unauthorized")(e) && !e.message.includes("cad_wrong"));
    assert.ok(mock.control.requests.every((line) => !line.includes(TOKEN)));
  });

  it("manages projects", async () => {
    const project = await client.createProject("براکت");
    assert.ok((await client.listProjects()).some((p) => p.id === project.id));
    assert.equal((await client.renameProject(project.id, "new")).name, "new");
    await assert.rejects(client.state("p_missing"), fails(404, "not_found"));
  });

  it("leaves deleting to the person", async () => {
    const project = await client.createProject("kept");
    mock.control.requests.length = 0;
    await assert.rejects(client.deleteProject(project.id), fails(403, "delete_on_site"));
    assert.equal(mock.control.requests.length, 0);
    assert.equal((await client.getProject(project.id)).name, "kept");
  });

  it("applies changes, undoes and reports errors", async () => {
    const { id } = await client.createProject("plate");
    const state = await client.applyChanges(id, [ops.setParameters({ w: 80 }), ops.addFeatures(box)]);
    assert.ok(state.build.ok);
    assert.equal(state.version, 2);
    const changed = await client.applyChanges(id, [ops.updateFeature("base", { distance: 10 })], { baseVersion: 2 });
    assert.equal(changed.doc.features[1]?.distance, 10);
    await assert.rejects(client.applyChanges(id, [ops.deleteFeatures("base")], { baseVersion: 2 }), fails(409, "version_conflict"));
    await assert.rejects(client.applyChanges(id, [ops.deleteFeatures("ghost")]), (e: CadError) => e.hint.includes("base_sk"));
    assert.equal((await client.undo(id)).doc.features[1]?.distance, 8);
    assert.equal((await client.redo(id)).doc.features[1]?.distance, 10);
    assert.ok((await client.waitForBuild(id, 2)).version >= 2);
    const failed = await client.applyChanges(id, [ops.addFeatures([{ id: "r", type: "fillet", mockError: "too large" }])]);
    assert.equal(failed.build.ok, false);
    assert.equal(failed.build.features.at(-1)?.error?.message, "too large");
  });

  it("sends render options as JSON", async () => {
    const { id } = await client.createProject("r");
    const png = await client.render(id, "top", { face: { side: "+Z" }, zoom: 3 });
    assert.equal(Buffer.from(png.slice(1, 4)).toString(), "PNG");
    const line = mock.control.requests.at(-1)!;
    assert.ok(line.includes("view=top") && line.includes("zoom=3") && line.includes("face=%7B%22side%22"));
  });

  it("exports into the folder, with a short or a long report", async () => {
    const { id } = await client.createProject("part");
    for (const long of [false, true]) {
      mock.control.longReport = long;
      const result = await client.exportToFile(id, "step", folder);
      assert.equal(result.path, join(folder, "part.step"));
      assert.equal(result.report.ok, true);
      assert.ok((await readFile(result.path, "utf8")).startsWith("ISO-10303-21"));
    }
  });

  it("retries when rate limited", async () => {
    mock.control.rateLimitNext = 2;
    const before = mock.control.requests.length;
    await client.listProjects();
    assert.equal(mock.control.requests.length - before, 3);
  });

  it("treats a running build as unfinished, not failed", async () => {
    const { id } = await client.createProject("heavy");
    mock.control.busy = 2;
    const state = await client.applyChanges(id, [ops.addFeatures(box)]);
    assert.equal(state.build.status, "running");
    assert.equal(state.build.progress?.total, 2);
    assert.notEqual((await client.waitForBuild(id, state.version)).build.status, "running");
  });

  it("asks again after 202", async () => {
    const { id } = await client.createProject("heavy");
    mock.control.busy = 2;
    const before = mock.control.requests.length;
    await client.render(id);
    assert.equal(mock.control.requests.length - before, 3);
    mock.control.busy = 1;
    assert.equal((await client.export(id, "step")).report.ok, true);
    mock.control.busy = 1;
    assert.deepEqual(await client.geometry(id), { faces: [], edges: [] });
  });

  it("gives up after the build timeout", async () => {
    const hasty = new CadClient(TOKEN, mock.url, 150_000, 100);
    const { id } = await hasty.createProject("stuck");
    mock.control.busy = 1000;
    await assert.rejects(hasty.render(id), /still building/);
    await assert.rejects(hasty.waitForBuild(id), /not built in time/);
  });

  it("uploads and imports a file", async () => {
    const { id } = await client.createProject("imp");
    const fileId = await client.uploadFile(id, Buffer.from("ISO-10303-21;\n"));
    assert.deepEqual(mock.uploads, ["ISO-10303-21;\n"]);
    const imported = await client.importFile(id, fileId, "rebuild");
    assert.equal(imported.features[0]?.type, "imported");
    assert.deepEqual(importOps(imported).map((o) => o.op), ["add_features"]);
  });

  it("works in sessions", async () => {
    const { id } = await client.createProject("team");
    const session = await client.startWork(id, { worker: "a", part: "base" });
    assert.equal((await session.addFeatures(box)).version, 2);
    assert.deepEqual((await session.undo()).doc.features, []);
    await assert.rejects(client.startWork(id, { worker: "b", part: "base" }), fails(200, "part_taken"));
    await session.finish("done");
    assert.equal(mock.sessions.size, 0);
    await assert.rejects(session.addFeatures(box), fails(200, "invalid"));
  });

  it("calls a tool again while it answers running", async () => {
    const { id } = await client.createProject("tools");
    client.pollIntervalMs = 10;
    const calls: Array<[string, () => Promise<unknown>]> = [
      ["find", () => client.find(id, "calculation", { query: "key" })],
      ["add", () => client.add(id, "part", { items: [{ id: "x", size: "M6" }] })],
      ["calculate", () => client.calculate(id, "key_stress", { torque: "1 N*m" })],
      ["check_model", () => client.checkModel(id, { assertions: ["interference = 0"] })],
      ["make", () => client.make(id, "drawing")],
    ];
    for (const [tool, call] of calls) {
      mock.control.running = 2;
      mock.control.calls.length = 0;
      assert.deepEqual(await call(), { ok: true, tool });
      assert.equal(mock.control.calls.length, 3);
      assert.deepEqual(mock.control.calls[0], mock.control.calls[2]); // the same arguments each time
    }
    mock.control.running = 1000;
    await assert.rejects(client.callUntilDone("check_model", { project_id: id }, 50), /not finished/);
    mock.control.running = 0;
  });

  it("repeats only what a restarting server did not run", async () => {
    client.restartWaitMs = 10;
    mock.control.restarting = 2;
    const { id } = await client.createProject("restart"); // REST
    mock.control.restarting = 2;
    assert.equal((await client.find(id)).ok, true); // tool
    mock.control.cutByRestart = 1;
    mock.control.calls.length = 0;
    await assert.rejects(client.add(id, "part", { items: [] }), fails(200, "server_restarting"));
    assert.equal(mock.control.calls.length, 0);
    mock.control.restarting = 100;
    await assert.rejects(client.find(id), fails(200, "server_restarting"));
    mock.control.restarting = 0;
  });

  it("reads live events until the server closes", async () => {
    const stream = await client.events("p_1");
    const seen: string[] = [];
    for await (const event of stream) seen.push(event.type);
    assert.deepEqual(seen, ["state", "building"]);
  });
});
