/**
 * Builds one of the parts in ../examples (a part.json) and writes its picture and STEP file.
 *
 *   export CAD_MCP_URL=...        # your private link from the Agents page
 *   npm run example:part -- 03-pipe-flange [output folder] [--delete]
 */
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

import { CadClient, type CadDocument } from "../src/index.js";

const args = process.argv.slice(2);
const remove = args.includes("--delete");
const [name, out = "build-out"] = args.filter((a) => a !== "--delete");
if (!name) throw new Error("name an example folder, e.g. 03-pipe-flange");

// Compiled to typescript/dist/examples, three levels below the repository root.
const file = join(import.meta.dirname, "../../../examples", name, "part.json");
const doc = JSON.parse(await readFile(file, "utf8")) as CadDocument;

const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL ?? "");
const project = await client.createProject(`example ${name}`);
try {
  let state = await client.applyChanges(project.id, [{ op: "set_document", doc }]);
  // "running" is not a failure: a heavy part takes a while.
  if (state.build.status === "running") state = await client.waitForBuild(project.id, state.version);
  if (!state.build.ok || !state.build.props) throw new Error(JSON.stringify(state.build));
  const { solids, bbox, volume_mm3 } = state.build.props;
  console.log(`${name}: ok, ${solids} bodies, ${bbox.size.map((s) => +s.toFixed(2)).join(" x ")} mm, ${volume_mm3.toFixed(0)} mm3`);
  await mkdir(out, { recursive: true });
  await writeFile(join(out, `${name}.png`), await client.render(project.id, "iso"));
  const step = await client.exportToFile(project.id, "step", join(out, `${name}.step`));
  console.log("wrote", step.path, "- step ok:", step.report.ok);
  if (!remove) console.log("watch it:", project.url);
} finally {
  if (remove) await client.deleteProject(project.id);
}
