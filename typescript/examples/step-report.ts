/**
 * Builds a part, checks it, and saves its STEP file together with the validation report.
 * The report says what the platform found when it read the file back; it does not say
 * that a commercial CAD program opens it (not tried).
 *
 *   export CAD_MCP_URL=...        # your private link from the Agents page
 *   npm run example:report -- [example folder] [output folder] [--delete]
 */
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

import { CadClient, type CadDocument } from "../src/index.js";

const args = process.argv.slice(2);
const remove = args.includes("--delete");
const [name = "06-bearing-housing", out = "build-out"] = args.filter((a) => a !== "--delete");

// Compiled to typescript/dist/examples, three levels below the repository root.
const file = join(import.meta.dirname, "../../../examples", name, "part.json");
const doc = JSON.parse(await readFile(file, "utf8")) as CadDocument;

const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL ?? "");
const project = await client.createProject(`step report ${name}`);
try {
  let state = await client.applyChanges(project.id, [{ op: "set_document", doc }]);
  state = await client.waitForBuild(project.id, state.version);
  if (!state.build.ok) throw new Error(JSON.stringify(state.build));

  const check = await client.checkModel(project.id);
  console.log(`check_model: ${check.verdict}`);
  for (const problem of check.problems.items) console.log(`  ${problem.severity}: ${problem.message}`);
  for (const skipped of check.not_checked) console.log("  NOT CHECKED:", skipped);
  if (check.verdict === "FAIL") throw new Error("STOPPED: the model check failed, so nothing was exported.");
  if (check.verdict !== "PASS") console.log("This is not a pass: tell the person what is listed as not checked.");

  const step = await client.export(project.id, "step");
  await mkdir(out, { recursive: true });
  await writeFile(join(out, `${name}.step`), step.data);
  const report = { model_version: step.version, size_bytes: step.data.length, ...step.report };
  await writeFile(join(out, `${name}.report.json`), `${JSON.stringify(report, null, 1)}\n`);
  for (const [key, value] of Object.entries(report)) console.log(`  ${key}: ${JSON.stringify(value)}`);
  console.log(`written to ${out}/`);
  if (!remove) console.log("watch it:", project.url);
  if (!step.report.ok) throw new Error("the exported file did not pass the platform's re-import check");
} finally {
  if (remove) await client.deleteProject(project.id);
}
