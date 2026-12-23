# Example parts

From simple to hard. Each folder holds the document (`part.json`), a picture rendered by the platform,
an explanation and a prompt in English and Persian.

| Part | Bodies | Size (mm) |
|---|---|---|
| [Mounting plate](01-mounting-plate/) | 1 | 100 x 60 x 8 |
| [L bracket with gusset](02-l-bracket/) | 1 | 80 x 50 x 60 |
| [Pipe flange](03-pipe-flange/) | 1 | 120 x 120 x 32 |
| [Stepped shaft with keyway](04-shaft-keyway/) | 1 | 120 x 36 x 36 |
| [V pulley](05-v-pulley/) | 1 | 90 x 90 x 22 |
| [Bearing housing](06-bearing-housing/) | 1 | 124 x 40 x 80 |
| [Heat sink](07-heat-sink/) | 1 | 80 x 60 x 27 |
| [Electronics box with lid](08-box-with-lid/) | 2 | 100 x 68 x 52.4 |
| [Hinge with pin](09-hinge/) | 3 | 72.2 x 64 x 12 |
| [Spur gear](10-spur-gear/) | 1 | 52 x 52 x 21 |
| [Planetary gear set, 4 : 1](11-planetary-gearbox/) | 6 | 102 x 102 x 32 |
| [STEP file turned into an editable part](12-step-to-editable/) | 1 | 90 x 60 x 24 |
| [Gearbox input shaft with bolts and calculations](13-gearbox-shaft/) | 23 | 86 x 126 x 126 |
| [STEP export with its report](14-step-export/) | 1 | (the bearing housing) |

The last two are scripts (`gear_shaft.py`, `step_report.py`), not a `part.json`; both were run on the live
platform on 2026-12-23.

Every `part.json` was built on the live platform on 2026-12-23: the build succeeded, the solid was valid
and the exported STEP passed the platform's own re-import check. The files have not been opened in
SolidWorks or CATIA.

The prompts describe the part in words. An agent's result will not be identical to `part.json`, and the
prompts were not run one by one against an agent.

## Build them
```bash
pip install -e python
export CAD_MCP_URL=...                       # your private link from the Agents page
python examples/build.py 03-pipe-flange      # keeps the project so you can look at it
python examples/build.py --all               # every part, one project each
python examples/step_to_part.py              # upload a STEP file and rebuild it
python examples/sub_agents.py                # two workers on one project
python examples/gear_shaft.py                # parts from the library, calculations, checks
python examples/step_report.py               # STEP file plus its validation report
```
Every run creates a project that stays in your account. Delete the ones you do not need on the site:
an agent token cannot delete projects.

The TypeScript equivalent is `npm run example:part -- 03-pipe-flange` in [`typescript/`](../typescript).
