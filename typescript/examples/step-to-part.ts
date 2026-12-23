/**
 * Turns a STEP file into an editable part and says how much of it really is editable.
 *
 *   export CAD_MCP_URL=...        # your private link from the Agents page
 *   npm run example:step -- [file.step] [--delete]
 */
import { join } from "node:path";

import { CadClient, importDocument } from "../src/index.js";

const args = process.argv.slice(2);
const remove = args.includes("--delete");
// Compiled to typescript/dist/examples, three levels below the repository root.
const file = args.find((a) => a !== "--delete") ?? join(import.meta.dirname, "../../../examples/12-step-to-editable/boss-plate.step");

const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL ?? "");
const project = await client.createProject("from STEP");
try {
  const fileId = await client.uploadFile(project.id, file);
  const rebuilt = await client.importFile(project.id, fileId, "rebuild"); // waits; can take minutes
  let state = await client.applyChanges(project.id, [{ op: "set_document", doc: importDocument(rebuilt) }]);
  state = await client.waitForBuild(project.id, state.version);
  if (!state.build.ok || !state.build.props) throw new Error(JSON.stringify(state.build));
  for (const body of rebuilt.report.bodies ?? []) {
    console.log(`${body.status}: ${body.editable_faces} of ${body.faces} faces editable`);
  }
  console.log(`features: ${rebuilt.features.map((f) => f.type).join(", ")}; volume ${state.build.props.volume_mm3.toFixed(1)} mm3`);
  if (!remove) console.log("watch it:", project.url);
} finally {
  if (remove) await client.deleteProject(project.id);
}
