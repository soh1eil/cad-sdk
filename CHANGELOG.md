# Changelog

## 0.1.4 (2026-12-24)
- An agent token can no longer delete a project (the server answers 403). `delete_project` /
  `deleteProject` now always raise `CadError` (`delete_on_site`) without calling the server: delete
  projects on the site, signed in.
- The examples no longer take `--delete`; their projects stay in your account. The live tests keep one
  project each and reuse it.

## 0.1.3 (2026-12-23)
- Both clients: `find`, `add`, `calculate`, `check_model` / `checkModel` and `make`; a tool that answers
  status `running` is called again with the same arguments (`call_until_done` / `callUntilDone`).
- `server_restarting`: a call the server did not run is repeated after a pause; a call cut off half way
  is raised with its hint.
- New examples: a gearbox input shaft with bolts, bearings and calculations, and a STEP export with its
  validation report.
- Docs and skill: standard parts, calculations, model checks; some design tools are switched off.
- Calculations have a `verdict` (`pass`, `fail`, `incomplete`) and `not_checked`; new types `Calculation`
  and `CheckReport`. The examples stop on a failure and never present an incomplete result as passed.

## 0.1.2 (2026-12-23)
- Both clients: upload a STEP file, import it (exact or rebuilt) with waiting, and work sessions for several
  agents on one project; `call_tool` / `callTool` for any platform tool.
- New examples: a STEP file turned into an editable part, and two workers on one project. The spur gear and
  planetary examples now use the platform's `gear` feature.
- New page on running several agents; docs and skill cover gears, springs, threads, frames, constrained
  sketches, sheet metal and STEP import.

## 0.1.1 (2026-12-23)
- Both clients handle long builds: a change may answer with build status `running` (not a failure), and
  `202` answers of render, geometry and export are asked again after `Retry-After`.
- New: `build_timeout` (default 30 minutes), `State.building`, `Build.status` and `progress`;
  `wait_for_build` waits until the build has finished.
- Docs and skill: what to do with `running`; `wait_for_build`; removed the limits on features, pattern
  instances, path segments and build time, which the platform no longer has.

## 0.1.0 (2026-12-23)
First public release.

- Python and TypeScript clients for the REST and live-event API.
- Offline tests against a mock, and optional tests against the real platform.
- Eleven example parts, from a mounting plate to a planetary gear set.
- Ready prompts in English and Persian.
- A skill that teaches an agent to work with the platform.
