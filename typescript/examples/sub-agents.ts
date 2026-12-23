/**
 * Two workers build one project at the same time, each in its own session and part.
 *
 *   export CAD_MCP_URL=...        # your private link from the Agents page
 *   npm run example:team -- [--delete]
 */
import { CadClient, CadError, ops, type Feature, type WorkSession } from "../src/index.js";

const base: Feature[] = [
  { id: "base_sk", type: "sketch", plane: "XY", entities: [{ kind: "rect", w: "width", h: "width" }] },
  { id: "base_body", type: "extrude", sketch: "base_sk", distance: "base_t", operation: "new" },
];
const peg: Feature[] = [
  { id: "peg_sk", type: "sketch", plane: { base: "XY", offset: "base_t" }, entities: [{ kind: "circle", at: [0, 0], d: "peg_d" }] },
  { id: "peg_body", type: "extrude", sketch: "peg_sk", distance: 12, operation: "new" },
];

async function work(session: WorkSession, features: Feature[]) {
  const state = await session.addFeatures(features);
  if (!state.build.ok) throw new Error(JSON.stringify(state.build));
}

const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL ?? "");
const project = await client.createProject("two workers");
console.log("watch it:", project.url);
try {
  // The lead fixes what the parts share before anyone starts.
  await client.applyChanges(project.id, [ops.setParameters({ width: 40, base_t: 5, peg_d: 10 })]);
  const a = await client.startWork(project.id, { worker: "base", part: "base plate" });
  const b = await client.startWork(project.id, { worker: "peg", part: "peg" });
  await Promise.all([work(a, base), work(b, peg)]);
  try {
    await b.applyChanges([ops.updateFeature("base_body", { distance: 7 })]); // not its part
  } catch (error) {
    if (!(error instanceof CadError)) throw error;
    console.log("refused:", error.code);
  }
  await a.finish("base plate done");
  await b.finish("peg done");
  const state = await client.waitForBuild(project.id);
  console.log(`build ok=${state.build.ok}, ${state.build.props?.solids} bodies`);
} finally {
  if (process.argv.includes("--delete")) await client.deleteProject(project.id);
}
