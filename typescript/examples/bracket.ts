/**
 * Builds an L bracket, watches the live events, renders it and writes a STEP file.
 *
 *   export CAD_MCP_URL=...        # your private link from the Agents page
 *   npm run example -- [folder]
 */
import { writeFile } from "node:fs/promises";
import { join } from "node:path";

import { CadClient, ops } from "../src/index.js";

const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL ?? "");
const out = process.argv[2] ?? ".";

const project = await client.createProject("L bracket");
console.log("watch it being built:", project.url);

const stream = await client.events(project.id);
const watching = (async () => {
  for await (const event of stream) console.log("  event:", event.type, "version" in event ? event.version : "");
})();

// One atomic change: parameters, profile and body build once.
let state = await client.applyChanges(project.id, [
  ops.setParameters({ length: 60, rise: 50, t: 6, width: 40 }),
  ops.addFeatures([
    {
      id: "profile", type: "sketch", plane: "XZ",
      entities: [{
        kind: "path", start: [0, 0], closed: true,
        segments: [{ to: ["length", 0] }, { to: ["length", "t"] }, { to: ["t", "t"] }, { to: ["t", "rise"] }, { to: [0, "rise"] }],
      }],
    },
    { id: "body", type: "extrude", sketch: "profile", distance: "width", direction: "both" },
  ]),
]);
state = await client.waitForBuild(project.id, state.version); // no-op unless still building
if (!state.build.ok) throw new Error(JSON.stringify(state.build));

// Holes in the base plate (points are relative to the centre of the face) and a rounded corner.
state = await client.applyChanges(project.id, [
  ops.addFeatures([
    { id: "holes", type: "hole", face: { near: [33, 0, 6] }, points: [[10, 10], [10, -10]], d: 6, through_all: true },
    { id: "soften", type: "fillet", edges: { near: [[6, 0, 6]] }, radius: 4 },
  ]),
], { baseVersion: state.version });
state = await client.waitForBuild(project.id, state.version);
if (!state.build.ok || !state.build.props) throw new Error(JSON.stringify(state.build));
console.log(`volume ${state.build.props.volume_mm3.toFixed(0)} mm3, faces ${state.build.props.faces}`);

await writeFile(join(out, "bracket.png"), await client.render(project.id, "iso"));
const exported = await client.exportToFile(project.id, "step", out);
console.log("wrote", exported.path, "- report:", exported.report);
stream.close();
await watching;
