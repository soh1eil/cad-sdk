# cadclient (TypeScript)

A small typed client for the platform's REST API. Node 22 or newer, no runtime dependencies.
MIT licence. It is not on any package registry.

npm cannot install a subfolder of a Git repository directly, so clone, build, then install the folder:

```bash
git clone https://github.com/soh1eil/cad-sdk.git
cd cad-sdk/typescript && npm ci && npm run build
cd /path/to/your/project && npm install /path/to/cad-sdk/typescript
```

Meant for servers and scripts. It does not run in a web page: the API allows no cross-origin calls, and
a token does not belong in a browser.

## Connect
The SDK needs a **private link**. On <https://cad.soheil-dev.ir/agents>, open the section
«برنامه‌تان صفحهٔ ورود باز نمی‌کند؟» ("your program cannot open a sign-in page?"), name the connection and
create the link. It looks like `https://api.cad.soheil-dev.ir/mcp/t/<token>` and is shown only once.
(The browser sign-in that chat clients use is not supported by this SDK.)
Put it in an environment variable, never in your code:

```ts
import { CadClient, ops } from "cadclient";

const client = CadClient.fromMcpUrl(process.env.CAD_MCP_URL!);
const project = await client.createProject("Plate");
const state = await client.applyChanges(project.id, [
  ops.setParameters({ width: 80 }),
  ops.addFeatures([
    { id: "sk", type: "sketch", plane: "XY", entities: [{ kind: "rect", w: "width", h: 40 }] },
    { id: "body", type: "extrude", sketch: "sk", distance: 8 },
  ]),
]);
if (!state.build.ok) console.error(state.build);
console.log(project.url); // watch it in the browser
await client.exportToFile(project.id, "step", ".");
```
The token gives access to all your projects. See [SECURITY.md](../SECURITY.md).

## What there is
| | |
|---|---|
| Projects | `listProjects`, `createProject`, `getProject`, `renameProject` |
| Changes | `applyChanges` (atomic, one build) with `ops.*`; `undo`, `redo`, `versions`, `restore` |
| Build | returned by every change as `State`; `state`, `waitForBuild` |
| Results | `geometry`, `render` (PNG; `target`/`face`/`edge`, `zoom`, `section`), `export`, `exportToFile` (with the validation report) |
| Parts and numbers | `find`, `add`, `calculate` |
| Checks and drawings | `checkModel`, `make` |
| Live | `events` (state, building, activity, presence) |

## Deleting a project
An agent token cannot delete a project; only you can, signed in on the [site](https://cad.soheil-dev.ir).
`client.deleteProject` rejects with `CadError` (status 403, code `delete_on_site`) without calling the server.

## Long builds
A heavy part can take minutes. `applyChanges` then answers with `state.build.status === "running"`.
**That is not a failure**: the change is saved, and `ok`, `features` and `props` still describe the last
finished build. Do not send the change again:

```ts
let state = await client.applyChanges(project.id, operations);
if (state.build.status === "running") state = await client.waitForBuild(project.id, state.version);
```
`render`, `geometry` and `export` wait by themselves. Both give up after the build timeout (default
30 minutes, the fourth argument of `new CadClient`); the build goes on and you can ask again.

## Parts, calculations, checks
```ts
await client.add(project.id, "part", { items: [
  { id: "iso4762_socket_head", size: "M8", hole: { feature: "bolt_holes", all: true } },
  { id: "deep_groove_ball_bearing", size: "6204", at: [30, 0, 0], axis: "+X" },
] });
const run = await client.calculate(project.id, "key_stress",
  { torque: "40 N*m", d: "18 mm", width: "6 mm", height: "6 mm", length: "16 mm" }, { save_as: "key" });
const report = await client.checkModel(project.id, { assertions: ["interference = 0"] });
```
`find(project.id, "calculation", { query: "key" })` searches, and with `id` lists the inputs. Read
`failed_items` of `add`; `verdict`, `not_checked`, `warnings` and `unconfirmed` of `calculate`; `verdict`
and `not_checked` of `checkModel`. The answers are the tools' own objects, typed `Calculation` and
`CheckReport`.

```ts
if (run.verdict === "fail") throw new Error("the calculation does not hold");
if (run.verdict !== "pass") console.log("not checked:", run.not_checked); // "incomplete" is not a pass
```
`run.ok` only says that the calculator ran. A check with `status: "not_checked"` has `ok` false and no
safety factor, although nothing failed.

A tool may answer status `"running"`. These methods (and `callUntilDone`) then call it again with the same
arguments every `pollIntervalMs`, up to the build timeout. When a restarting server says it did not run a
call, the client waits `restartWaitMs` and repeats it; a call cut off half way throws `CadError`
(`server_restarting`), because it may have saved something: read the project first.

## STEP files
```ts
const fileId = await client.uploadFile(project.id, "part.step");          // up to 20 MB
const result = await client.importFile(project.id, fileId, "rebuild");    // or "exact"; waits until done
console.log(result.report.bodies);                                        // how much is editable
await client.applyChanges(project.id, importOps(result));                 // nothing is added until you do this
```
Foreign files often stay partly not editable.

## Work sessions (several agents)
```ts
const session = await client.startWork(project.id, { worker: "gears", part: "gear train" });
await session.addFeatures([{ id: "gears_sun", type: "gear", module: 2, teeth: 18, width: 10 }]);
await session.finish();
```
Another session's part is refused (`CadError` code `part_owned`). See
[../docs/sub-agents.md](../docs/sub-agents.md). `client.callTool(name, args)` reaches any other tool.

## Errors
A failing build is still saved: look at `state.build`, then fix or `undo`.
Other failures throw `CadError` with `status`, `code`, `message` and `hint`.
Rate-limited calls are retried a few times.

## Examples and tests
[`examples/bracket.ts`](examples/bracket.ts) builds an L bracket, follows the events, renders it and
writes STEP. [`examples/build.ts`](examples/build.ts) builds any part from [`../examples`](../examples).

```bash
npm ci
npm test                              # offline, against a small mock
CAD_MCP_URL=... npm run test:live     # optional, against the real platform
npm run example:part -- 03-pipe-flange
npm run example:shaft                 # gearbox shaft with bolts and calculations
npm run example:report                # STEP export with its report
```

The offline tests check the client's requests and answer handling only; the mock does no geometry.
