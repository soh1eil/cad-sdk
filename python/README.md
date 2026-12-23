# cadclient (Python)

A small typed client for the platform's REST API. Python 3.10 or newer, standard library only;
live events need `websockets`. MIT licence. It is not on any package registry: install it from GitHub.

```bash
pip install "cadclient[live] @ git+https://github.com/soh1eil/cad-sdk.git#subdirectory=python"
```

## Connect
The SDK needs a **private link**. On <https://cad.soheil-dev.ir/agents>, open the section
«برنامه‌تان صفحهٔ ورود باز نمی‌کند؟» ("your program cannot open a sign-in page?"), name the connection and
create the link. It looks like `https://api.cad.soheil-dev.ir/mcp/t/<token>` and is shown only once.
(The browser sign-in that chat clients use is not supported by this SDK.)
Put it in an environment variable, never in your code:

```python
import os
from cadclient import Client, ops

client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
project = client.create_project("Plate")
state = client.apply_changes(project.id, [
    ops.set_parameters(width=80),
    ops.add_features(
        {"id": "sk", "type": "sketch", "plane": "XY", "entities": [{"kind": "rect", "w": "width", "h": 40}]},
        {"id": "body", "type": "extrude", "sketch": "sk", "distance": 8}),
])
assert state.ok, state.errors
print(project.url)                                  # watch it in the browser
client.export_to_file(project.id, "step", ".")
```

The token gives access to all your projects. See [SECURITY.md](../SECURITY.md).

## What there is
| | |
|---|---|
| Projects | `list_projects`, `create_project`, `get_project`, `rename_project` |
| Changes | `apply_changes` (atomic, one build) with `ops.*`; `undo`, `redo`, `versions`, `restore` |
| Build | returned by every change as `State`; `state`, `wait_for_build` |
| Results | `geometry`, `render` (PNG; `target`/`face`/`edge`, `zoom`, `section`), `export`, `export_to_file` (with the validation report) |
| Parts and numbers | `find`, `add`, `calculate` |
| Checks and drawings | `check_model`, `make` |
| Live | `events` (state, building, activity, presence) |

## Deleting a project
An agent token cannot delete a project; only you can, signed in on the [site](https://cad.soheil-dev.ir).
`client.delete_project` raises `CadError` (status 403, code `delete_on_site`) without calling the server.

## Long builds
A heavy part can take minutes. `apply_changes` then answers with `state.building` set (build status
`"running"`). **That is not a failure**: the change is saved, and `ok`, `features` and `props` still
describe the last finished build. Do not send the change again:

```python
if state.building:
    state = client.wait_for_build(project.id, state.version)
```
`render`, `geometry` and `export` wait by themselves. Both give up after `build_timeout` seconds
(default 1800, an argument of `Client`) with `TimeoutError`; the build goes on and you can ask again.

## Parts, calculations, checks
```python
client.add(project.id, "part", items=[
    {"id": "iso4762_socket_head", "size": "M8", "hole": {"feature": "bolt_holes", "all": True}},
    {"id": "deep_groove_ball_bearing", "size": "6204", "at": [30, 0, 0], "axis": "+X"}])
run = client.calculate(project.id, "key_stress", {"torque": "40 N*m", "d": "18 mm",
                       "width": "6 mm", "height": "6 mm", "length": "16 mm"}, save_as="key")
report = client.check_model(project.id, assertions=["interference = 0"])
```
`find(project.id, "calculation", query="key")` searches, and with `id=` lists the inputs. Read
`failed_items` of `add`; `verdict`, `not_checked`, `warnings` and `unconfirmed` of `calculate`; `verdict`
and `not_checked` of `check_model`. The answers are the tools' own dictionaries (types `Calculation` and
`CheckReport`).

```python
if run["verdict"] == "fail":
    raise SystemExit("the calculation does not hold")
if run["verdict"] != "pass":                      # "incomplete" is not a pass
    print("not checked:", run["not_checked"])
```
`run["ok"]` only says that the calculator ran. A check with `status: "not_checked"` has `ok` false and no
safety factor, although nothing failed.

A tool may answer status `"running"`. These methods (and `call_until_done`) then call it again with the
same arguments every `poll_interval` seconds, up to `build_timeout`. When a restarting server says it did
not run a call, the client waits `restart_wait` seconds and repeats it; a call cut off half way raises
`CadError` (`server_restarting`), because it may have saved something: read the project first.

## STEP files
```python
file_id = client.upload_file(project.id, "part.step")          # up to 20 MB
result = client.import_file(project.id, file_id, "rebuild")    # or "exact"; waits until done
print(result.report.get("bodies"))                             # how much is editable
client.apply_changes(project.id, result.ops())                 # nothing is added until you do this
```
Foreign files often stay partly not editable.

## Work sessions (several agents)
```python
with client.start_work(project.id, worker="gears", part="gear train") as session:
    state = session.add_features({"id": "gears_sun", "type": "gear", "module": 2, "teeth": 18, "width": 10})
```
Another session's part is refused (`CadError` code `part_owned`). See
[../docs/sub-agents.md](../docs/sub-agents.md). `client.call_tool(name, arguments)` reaches any other tool.

## Errors
A failing build is still saved: look at `state.ok` and `state.errors`, then fix or `undo`.
Other failures raise `CadError` with `status`, `code`, `message` and `hint`.
Rate-limited calls are retried a few times.

## Examples and tests
[`examples/bracket.py`](examples/bracket.py) builds an L bracket, follows the events, renders it and
writes STEP. More parts are in [`../examples`](../examples),
among them a gearbox shaft with bolts and calculations (`gear_shaft.py`) and a STEP export with its report
(`step_report.py`).

```bash
git clone https://github.com/soh1eil/cad-sdk.git && cd cad-sdk/python
pip install -e ".[test]"
pytest                                  # offline, against a small mock
CAD_MCP_URL=... pytest tests/test_live.py   # optional, against the real platform
```

The offline tests check the client's requests and answer handling only; the mock does no geometry.
