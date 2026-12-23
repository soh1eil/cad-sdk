/**
 * Optional test against the real platform: set CAD_MCP_URL to your private link.
 * An agent token cannot delete projects, so each test keeps one project of its own, reuses it
 * on the next run and empties it first.
 */
import assert from "node:assert/strict";
import { join } from "node:path";
import { it } from "node:test";

import { CadClient, importOps, ops } from "../src/index.js";

const link = process.env.CAD_MCP_URL;

async function scratchProject(client: CadClient, name: string) {
  const project = (await client.listProjects()).find((p) => p.name === name) ?? (await client.createProject(name));
  await client.applyChanges(project.id, [{ op: "set_document", doc: { schema: 1, units: "mm", parameters: [], features: [] } }]);
  return project;
}

it("builds, renders and exports on the real platform", { skip: !link && "CAD_MCP_URL is not set", timeout: 300_000 }, async () => {
  const client = CadClient.fromMcpUrl(link!);
  const { id } = await scratchProject(client, "sdk live test");
  let state = await client.applyChanges(id, [
    ops.setParameters({ w: 80 }),
    ops.addFeatures([
      { id: "sk", type: "sketch", plane: "XY", entities: [{ kind: "rect", w: "w", h: 40 }] },
      { id: "body", type: "extrude", sketch: "sk", distance: 8 },
    ]),
  ]);
  state = await client.waitForBuild(id, state.version);
  assert.ok(state.build.ok);
  assert.equal(state.build.props?.solids, 1);
  assert.equal((await client.render(id, "iso", { width: 320, height: 240 })).length > 100, true);
  const step = await client.export(id, "step");
  assert.equal(step.report.ok, true);
  assert.ok(Buffer.from(step.data).toString("utf8").startsWith("ISO-10303-21"));
});

it("uploads, imports and works in a session on the real platform", { skip: !link && "CAD_MCP_URL is not set", timeout: 300_000 }, async () => {
  const client = CadClient.fromMcpUrl(link!);
  // Compiled to typescript/dist/test, three levels below the repository root.
  const file = join(import.meta.dirname, "../../../examples/12-step-to-editable/boss-plate.step");
  const { id } = await scratchProject(client, "sdk live test: import");
  const imported = await client.importFile(id, await client.uploadFile(id, file));
  const session = await client.startWork(id, { worker: "test", part: "plate" });
  const state = await session.applyChanges(importOps(imported));
  await session.finish();
  assert.ok(state.build.ok);
  assert.ok(Math.abs((state.build.props?.volume_mm3 ?? 0) - 59914.8) < 1);
});
