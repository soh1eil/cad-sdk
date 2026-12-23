/**
 * A small gearbox input shaft: bolted gear wheel, bearings, key and the calculations.
 * The same model and numbers as examples/gear_shaft.py; the loads and material values
 * are assumptions for the example.
 *
 *   export CAD_MCP_URL=...        # your private link from the Agents page
 *   npm run example:shaft -- [--delete]
 */
import { CadClient, ops, type Feature } from "../src/index.js";

const TORQUE = 40; // N*m
const SPEED = 960; // rpm
const SUT = "570 MPa";
const SY = "310 MPa";
const BEARING_C = "12.8 kN"; // take it from your bearing maker's catalogue

// Shaft steps from the output end as [length, diameter].
const STEPS: Array<[number, number]> = [[30, 18], [14, 20], [2, 26], [10, 84], [14, 32], [2, 26], [14, 20]];
const BOLTS = 6;
const RADIUS = 32; // bolt circle 64
const FLANGE = 46;
const WHEEL = 56;

const around = (x: number, axis: string) =>
  Array.from({ length: BOLTS }, (_, i) => {
    const angle = (2 * Math.PI * i) / BOLTS;
    return { at: [x, +(RADIUS * Math.cos(angle)).toFixed(3), +(RADIUS * Math.sin(angle)).toFixed(3)], axis };
  });

const outline: Array<{ to: number[] }> = [];
let end = 0;
for (const [length, diameter] of STEPS) {
  outline.push({ to: [end, diameter / 2] }, { to: [end + length, diameter / 2] });
  end += length;
}
outline.push({ to: [end, 0] });

const features: Feature[] = [
  { id: "shaft_sk", type: "sketch", plane: "XY", entities: [{ kind: "path", start: [0, 0], segments: outline, closed: true }] },
  { id: "shaft", type: "revolve", name: "Input shaft", sketch: "shaft_sk", axis: "X", operation: "new" },
  { id: "key_sk", type: "sketch", plane: { base: "XY", offset: 5.5 }, entities: [{ kind: "slot", at: [15, 0], length: 16, d: 6 }] },
  { id: "keyway", type: "extrude", sketch: "key_sk", distance: 5, operation: "cut" },
  { id: "wheel", type: "gear", name: "Gear wheel", module: 3, teeth: 40, width: 14, bore: 32, plane: { base: "YZ", offset: WHEEL }, operation: "new", color: "#d9a520" },
  { id: "bolt_holes", type: "hole", name: "Bolt holes", face: { near: [WHEEL + 14, 45, 0] }, points: around(0, "+X").map((p) => p.at.slice(1)), d: 9, through_all: true },
];

// Radial load of the wheel (20 degrees) shared by the bearings at x = 37 and 79.
const force = (2 * TORQUE) / 0.12 / Math.cos((20 * Math.PI) / 180);
const reaction = (force * (63 - 37)) / (79 - 37);
const moment = ((force - reaction) * (63 - 37)) / 1000;
const torque = `${TORQUE} N*m`;
const calculations: Array<[string, string, Record<string, unknown>]> = [
  ["output end, torsion", "shaft_combined_stress", { d: "18 mm", torque, yield_strength: SY, length: "30 mm" }],
  ["fatigue at the bearing seat", "shaft_fatigue", { d: "20 mm", Sut: SUT, Sy: SY, Ma: `${moment.toFixed(1)} N*m`, Tm: torque, Kf: 1.6, Kfs: 1.4 }],
  ["key", "key_stress", { torque, d: "18 mm", width: "6 mm", height: "6 mm", length: "16 mm", allowable_shear: "90 MPa", allowable_bearing: "100 MPa" }],
  ["bolts in shear", "bolt_shear", { force: `${TORQUE / (RADIUS / 1000)} N`, d: "8 mm", bolts: BOLTS, property_class: "8.8" }],
  ["bolt preload", "bolt_preload", { d: "8 mm", property_class: "8.8" }],
  ["bearing life", "bearing_life", { C: BEARING_C, Fr: `${reaction.toFixed(0)} N`, speed: `${SPEED} rpm` }],
];

interface Calculation {
  results: Record<string, unknown>;
  checks: Array<{ name: string; ok: boolean; safety_factor: number }>;
  warnings: string[];
}

const remove = process.argv.includes("--delete");
const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL ?? "");
const project = await client.createProject("gearbox input shaft");
try {
  if (!remove) console.log("watch it:", project.url);
  let state = await client.applyChanges(project.id, [ops.addFeatures(features)]);
  state = await client.waitForBuild(project.id, state.version);
  if (!state.build.ok) throw new Error(JSON.stringify(state.build));

  // Many parts in one call: the screws seat themselves in the holes.
  const added = (await client.add(project.id, "part", {
    items: [
      { id: "iso4762_socket_head", size: "M8", params: { L: 35 }, hole: { feature: "bolt_holes", all: true } },
      { id: "deep_groove_ball_bearing", size: "6204", at: [30, 0, 0], axis: "+X" },
      { id: "deep_groove_ball_bearing", size: "6204", at: [72, 0, 0], axis: "+X" },
      { id: "din6885a_parallel_key", size: "6x6", params: { L: 22 }, at: [15, 0, 5.5], axis: "+Z" },
    ],
  })) as { items: Array<{ added?: string; confirmed?: boolean }>; failed_items: number };
  for (const item of added.items) {
    console.log("added:", item.added ?? item, item.confirmed === false ? "(dimensions from one source: check them)" : "");
  }
  if (added.failed_items) throw new Error("some parts were not added");

  // One part at many places. The nuts go on the face the washers report.
  const washers = (await client.add(project.id, "part", { id: "iso7089_plain_washer", size: "M8", places: around(FLANGE, "-X") })) as {
    added: string;
    ports: { face: { point: number[] } };
  };
  const nuts = await client.add(project.id, "part", { id: "iso4032_hex_nut", size: "M8", places: around(washers.ports.face.point[0] ?? 0, "-X") });
  console.log("added:", washers.added);
  console.log("added:", nuts.added);

  for (const [title, calculator, inputs] of calculations) {
    const answer = (await client.calculate(project.id, calculator, inputs, { save_as: title })) as unknown as Calculation;
    const results = Object.entries(answer.results).filter(([, v]) => !String(v).startsWith("None"));
    console.log(`\n${title} (${calculator}): ${results.map(([k, v]) => `${k}=${v}`).join(", ")}`);
    for (const check of answer.checks) console.log(`  check ${check.name}: ${check.ok ? "ok" : "FAILED"}, safety factor ${check.safety_factor.toFixed(2)}`);
    for (const warning of answer.warnings) console.log("  warning:", warning);
  }

  await client.callTool("set_material", { project_id: project.id, materials: { "*": "steel_1045" } });
  const report = (await client.checkModel(project.id, { assertions: ["interference = 0", `holes d 9 = ${2 * BOLTS}`] })) as {
    verdict: string;
    summary: string;
    not_checked: string[];
    assertions: Array<{ ok: boolean }>;
  };
  console.log(`\ncheck_model: ${report.verdict}. ${report.summary}`);
  for (const skipped of report.not_checked) console.log("  not checked:", skipped);
  if (report.assertions.some((a) => !a.ok)) throw new Error(JSON.stringify(report.assertions));

  state = await client.waitForBuild(project.id);
  console.log(`\n${state.build.props?.solids} bodies, ${state.build.props?.volume_mm3.toFixed(0)} mm3`);
} finally {
  if (remove) await client.deleteProject(project.id);
}
