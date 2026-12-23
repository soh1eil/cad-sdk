# CAD platform: your AI agent designs parts, you watch

[فارسی](README.fa.md) | English

[cad.soheil-dev.ir](https://cad.soheil-dev.ir) is an online CAD platform. You connect your own AI agent
to it over MCP; the agent builds a parametric part step by step; you see every step live in 3D in your
browser, edit the dimensions and download the result (STEP, STL, 3MF and more). The site's interface is
in Persian.

![A planetary gear set built on the platform](examples/11-planetary-gearbox/picture.png)

This repository holds the public side: [Python](python) and [TypeScript](typescript) clients,
[example parts](examples), [ready prompts](prompts), a page on
[running several agents](docs/sub-agents.md) and a [skill](skills/cad-parts/SKILL.md) for agents.
The platform's own source is not here.

## Connect in two minutes
You need an account on the site (accounts are by invitation). Every program gets the same address:

```
https://api.cad.soheil-dev.ir/mcp
```

Your program opens a page on the site; sign in if asked and press «اجازه می‌دهم» (allow).

| Client | Tested with this platform |
|---|---|
| Claude Code | yes, has worked |
| claude.ai | yes, has worked |
| ChatGPT | **not tested** |
| Codex | **not tested** |
| Other MCP clients | **not tested** |

Menu names in other products change; the steps follow their documentation as of December 2026.

### Claude Code
```bash
claude mcp add --transport http --scope user cad https://api.cad.soheil-dev.ir/mcp
claude mcp login cad
```
If your version has no `mcp login`, type `/mcp` inside Claude Code, choose `cad` and sign in.

### claude.ai
1. Open <https://claude.ai/customize/connectors>, choose **Add**, then **Add custom connector**.
2. Paste the address, **Continue**, keep **OAuth** as the sign-in method, **Add**.
3. Press **Connect** and allow.

On Team and Enterprise plans an owner adds the connector first.

### ChatGPT (not tested)
1. On the web, open <https://chatgpt.com/plugins>, press **+**, then **Add custom MCP server**.
2. Name it, paste the address as **Server URL**, choose **OAuth**, accept the warning, **Create as a plugin**.
3. Install the plugin, allow, and mention it with `@` in a chat.

Whether you can add a custom server depends on your plan and workspace settings.

### Codex (not tested)
```bash
codex mcp add cad --url https://api.cad.soheil-dev.ir/mcp
codex mcp login cad
```

### Any other MCP client (not tested)
It needs Streamable HTTP and OAuth sign-in. A typical configuration:

```json
{ "mcpServers": { "cad": { "type": "http", "url": "https://api.cad.soheil-dev.ir/mcp" } } }
```

If your program cannot open a sign-in page, create a **private link** at the bottom of
<https://cad.soheil-dev.ir/agents> and use it as the address, with sign-in off. The link is a password:
read [SECURITY.md](SECURITY.md).

### First request
```
Using the cad tools, make a flange 80 mm in diameter and 10 mm thick with a 30 mm centre hole and four M6
holes on a 60 mm circle. Make the sizes parameters and check the picture at the end.
```
The agent gives you a project link; open it and watch.

## The tools an agent gets
`get_guide`, `list_projects`, `create_project`, `get_project`, `start_work`, `finish_work`,
`wait_for_build`, `set_parameters`, `add_features`, `update_feature`, `delete_features`, `apply_changes`,
`list_geometry`, `measure`, `render_view`, `upload_file`, `import_file`, `export_model`, `undo`, `redo`.

## What it can model
Beyond sketches, extrudes, holes, fillets, shells and patterns, we built each of these on the live platform:
involute gears (external, internal, helical), a compression spring, an external thread and a threaded
hole, a welded frame of square tube, a constrained sketch (`csketch`), a sheet metal wall with a flange,
and STEP import (exact bodies, or rebuilt as an editable model). The guide lists more feature types; we have
not tried those.

A heavy part can take minutes. A reply with `build: "running"` is not a failure: the change is saved.
The agent should call `wait_for_build` (or repeat the same read, render or export call, which joins the
work already running) and should not send the change again.

## Use it from code
```bash
pip install "cadclient[live] @ git+https://github.com/soh1eil/cad-sdk.git#subdirectory=python"
```
```python
import os
from cadclient import Client, ops

client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])   # your private link
project = client.create_project("Plate")
state = client.apply_changes(project.id, [ops.add_features(
    {"id": "sk", "type": "sketch", "plane": "XY", "entities": [{"kind": "rect", "w": 80, "h": 40}]},
    {"id": "body", "type": "extrude", "sketch": "sk", "distance": 8})])
state = client.wait_for_build(project.id, state.version)   # "running" is not a failure
print(state.ok, project.url)
client.export_to_file(project.id, "step", ".")
```
See [python/](python/README.md) and [typescript/](typescript/README.md).

## Skill
[`skills/cad-parts`](skills/cad-parts/SKILL.md) teaches an agent the order of work and the pitfalls.
For Claude Code, copy the folder to `~/.claude/skills/cad-parts/` (or `.claude/skills/cad-parts/` in a project).

## Good to know
- **STEP files:** up to 20 MB through the upload address (in our test 19 MB went through and 21 MB was
  refused). Sent inside the MCP call as base64, a request above about 4 MB is refused, so that way only fits
  files of about 3 MB.
- **Rebuilding:** files from other CAD programs often stay partly not editable. Read the report.
- **SolidWorks and CATIA:** the platform writes STEP (AP242) and checks each file by reading it back.
  Opening the files in real SolidWorks or CATIA has **not been confirmed yet**. The `solidworks` export
  (a macro) is a beta and untested on a real SolidWorks.
- Parts an agent designs are not verified for strength or manufacture. Check them before you make them.

## Licence
[MIT](LICENSE) for this repository. It does not cover the hosted platform.
