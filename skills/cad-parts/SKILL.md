---
name: cad-parts
description: Design parametric mechanical parts on the CAD platform at cad.soheil-dev.ir through its MCP tools. Use when the user asks to design, change, check or export a part, bracket, flange, enclosure, shaft, gear, spring, thread, frame or sheet metal part, or turn a STEP file into an editable model, with the cad tools (create_project, add_features, render_view, export_model).
license: MIT
---

# CAD platform skill

You build a solid part step by step; the person watches it live in a browser and can edit dimensions.
This needs the platform's MCP server to be connected. If its tools are missing, tell the person to add
`https://api.cad.soheil-dev.ir/mcp` and sign in; do not ask them to paste a token into the chat.

## Order of work
1. Call `get_guide` once per session. It is the reference for features, selectors and coordinates;
   this skill does not repeat it, and the guide wins if they differ.
2. Settle what matters before modelling: overall size, what it mates with, holes and fasteners,
   material and how it will be made. Ask only about what would change the geometry; otherwise state the
   value you assume.
3. `create_project` (or `list_projects` to continue one) and give the person the returned url at once.
4. `set_parameters` for the driving sizes, with a short `label` in the person's language.
5. `add_features` in small steps: main body, then cuts and holes, then patterns, fillets and chamfers last.
6. After each call read `build_ok`, `bbox`, `volume_mm3` and `solids`. Compare them with what you expect.
7. Look at it with `render_view` (iso, then top or front). Zoom in on details; use `section` for anything inside.
8. `export_model` only when asked. Read the validation report before calling the file good.

## Habits that avoid trouble
- Write sizes as expressions of parameters (`"w/2 - inset"`), then changing one value keeps the part right.
- Give features short ids (`base_sk`, `base`, `bolt_circle`).
- Changes that depend on each other go in one `apply_changes`: one build, no half-changed part.
- A face normal points outward: a cut from a face needs `"direction": "reverse"`.
- Hole points and face sketches are measured from the face centre, not from the world origin. Where a
  face is irregular, cut from a base or offset plane with absolute coordinates instead.
- When a selector matches nothing or too much, call `list_geometry` and select with `{"near": [x, y, z]}`.
- Fillet and chamfer follow tangent chains: picking one straight side of a slot rounds the whole loop.

## Several bodies
- Start each separate part with `"operation": "new"` and finish it before starting the next: `add` fuses
  with whatever it touches, and `cut` cuts every body in its way.
- Leave a real gap between moving parts (for printing, often 0.2 to 0.3 mm) and confirm `solids` equals
  the number of parts you meant.
- The body count does not prove the parts do not overlap. Look at section views where they meet.

## Standard parts, calculations, checks
- Screws, nuts, washers, bearings, keys, profiles: `find`, then `add`. Put all parts in one call (`items`),
  one part at many places with `places`, screws into holes with `hole`. Do not model them by hand.
- Numbers come from `calculate` (find the calculator with `find what=calculation`), not from memory. State
  your loads and material values as assumptions; report warnings and `unconfirmed` results.
- Read the `verdict` of every calculation. On `fail`, stop and change the design or tell the person. On
  `incomplete`, never say it passed: name what is in `not_checked`. `ok: true` only means it ran.
- A design tool may answer `not_offered`: do the work with `calculate`, standard parts and features, and say
  that it was done by hand.
- Before calling a part right, `check_model` (add assertions such as `interference = 0`). It judges the
  stored calculations too. `FAIL`: fix it. `PARTIAL` is not a pass: say what was not checked. Tell the person when a part's dimensions are marked not confirmed.
- `make` draws and lists. A drawing with open errors is a draft.

## Gears
Use the `gear` feature (true involute; external or `"kind": "internal"`, `helix_angle` for helical); do not
draw teeth yourself. Meshing gears need the same module and pressure angle, the right centre distance and
the right `phase`; `get_guide` gives the formulas. Planetary: ring = sun + 2 x planet, and (sun + ring)
divisible by the number of planets. A little `backlash` (0.05 to 0.1 mm) keeps them apart. An involute
shape is not a strength check.

## Other ready feature types
Springs, threads, welded frames, constrained sketches (`csketch`, give relations and dimensions) and sheet
metal (`sheet_base`, `sheet_flange`, ...) have their own types: read their entry in `get_guide` before use.

## STEP files
`upload_file` without content returns a one-time upload address; POST the raw bytes there (up to 20 MB).
Sending the file as base64 only works for small files (about 3 MB). Then `import_file`: `exact` keeps the
bodies as they are, `rebuild` tries to make them editable. Repeat the call while status is `running`.
Nothing is in the model until you add the returned parameters and features. Tell the person how much is
editable; never call a partial rebuild complete.

## Sub-agents
Fix shared parameters and interfaces first. Each worker calls `start_work` with its own `worker` and
`part`, passes `session_id` on every change, prefixes its feature ids and calls `finish_work`. Use `force`
only by agreement. If a call answers `stopped_by_user`, stop and tell the person.

## Long builds
A reply with `build: "running"` is not a failure: the change is saved and the engine is still working.
Call `wait_for_build` until it says `done`, or repeat the same read, render or export call, which joins the
work already running. Do not send the change again, and do not report the part as finished before then.

## Running answers and restarts
Status `running` from a tool is not a failure: call it again with the same arguments. On `server_restarting`
follow the hint: repeat a call that was not run; after a call that was cut off, read the project first.

## Deleting
You cannot delete a project. If the person wants one gone, tell them to delete it on the site. Do not create
throwaway projects.

## Errors
A failed build is still saved. Fix the named feature with `update_feature` (only the changed fields) or
call `undo`. Read the hint; it usually names what was available.

## When reporting
Give the url, the key dimensions and parameters, what you assumed, and what you did not check. The
platform's STEP check is a re-import on the server; do not claim the file was tried in SolidWorks or
CATIA, and do not present the part as verified for strength.
