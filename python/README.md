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
| Projects | `list_projects`, `create_project`, `get_project`, `rename_project`, `delete_project` |
| Changes | `apply_changes` (atomic, one build) with `ops.*`; `undo`, `redo`, `versions`, `restore` |
| Build | returned by every change as `State`; `state`, `wait_for_build` |
| Results | `geometry`, `render` (PNG; `target`/`face`/`edge`, `zoom`, `section`), `export`, `export_to_file` (with the validation report) |
| Live | `events` (state, building, activity, presence) |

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

## Errors
A failing build is still saved: look at `state.ok` and `state.errors`, then fix or `undo`.
Other failures raise `CadError` with `status`, `code`, `message` and `hint`.
Rate-limited calls are retried a few times.

## Examples and tests
[`examples/bracket.py`](examples/bracket.py) builds an L bracket, follows the events, renders it and
writes STEP. More parts are in [`../examples`](../examples).

```bash
git clone https://github.com/soh1eil/cad-sdk.git && cd cad-sdk/python
pip install -e ".[test]"
pytest                                  # offline, against a small mock
CAD_MCP_URL=... pytest tests/test_live.py   # optional, against the real platform
```

The offline tests check the client's requests and answer handling only; the mock does no geometry.
