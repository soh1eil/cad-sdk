"""The client. Only the standard library is needed; live events need `websockets`."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Iterator, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from .models import Calculation, CheckReport, Export, Imported, Project, State
from .sessions import WorkSession

DEFAULT_URL = "https://api.cad.soheil-dev.ir"
RESTART_TRIES = 6


class CadError(Exception):
    """An answer other than success. `hint` says how to fix the request."""

    def __init__(self, status: int, code: str, message: str, hint: str = ""):
        super().__init__(f"{message} ({hint})" if hint else message)
        self.status = status
        self.code = code
        self.message = message
        self.hint = hint


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """The API never redirects, and a redirect must not carry the token elsewhere."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _error(status: int, body: bytes) -> CadError:
    try:
        error = json.loads(body)["error"]
        return CadError(status, error["code"], error["message"], error.get("hint", ""))
    except (ValueError, KeyError, TypeError):
        return CadError(status, "http_error", f"the server answered {status}")


def _filename(disposition: str, fallback: str) -> str:
    """The name from Content-Disposition, never a path."""
    marker = "filename*=UTF-8''"
    name = urllib.parse.unquote(disposition.split(marker, 1)[1]) if marker in disposition else fallback
    name = name.replace("\\", "/").rsplit("/", 1)[-1]
    return name if name not in ("", ".", "..") else fallback


class Client:
    """A connection with one agent token (from the Agents page of the site)."""

    def __init__(self, token: str, base_url: str = DEFAULT_URL, *, timeout: float = 150.0,
                 build_timeout: float = 1800.0):
        self._token = token
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.build_timeout = build_timeout
        """How long to keep asking for a result while the model is still building."""
        self.poll_interval = 3.0
        """Pause before a tool that answered "running" is called again."""
        self.restart_wait = 20.0
        """Pause before repeating a call that a restarting server did not run."""

    @classmethod
    def from_mcp_url(cls, mcp_url: str, **kwargs: Any) -> Client:
        """Accepts the link the site shows: https://host/mcp/t/<token>."""
        base, marker, token = mcp_url.strip().partition("/mcp/t/")
        if not marker or not token:
            raise ValueError("expected a link of the form https://host/mcp/t/<token>")
        return cls(token.strip("/"), base, **kwargs)

    def __repr__(self) -> str:  # never shows the token
        return f"Client(base_url={self.base_url!r})"

    # -- transport ----------------------------------------------------------
    def _send(self, method: str, path: str, body: Any = None) -> tuple[Any, bytes]:
        headers = {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body, allow_nan=False).encode()
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method)
        deadline = time.monotonic() + self.build_timeout
        attempt = 0
        restarts = 0
        while True:
            try:
                with _OPENER.open(request, timeout=self.timeout) as response:
                    if response.status != 202:
                        return response.headers, response.read()
                    # Still building: ask again, which joins the running work.
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"still building after {self.build_timeout} s")
                    time.sleep(float(response.headers.get("Retry-After") or 2))
                    continue
            except urllib.error.HTTPError as e:
                # A refused request was not carried out, so it is safe to repeat.
                if e.code == 429 and attempt < 3:
                    time.sleep(min(float(e.headers.get("Retry-After") or 5), 15))
                    attempt += 1
                    continue
                error = _error(e.code, e.read())
                # Retry-After on this answer means the restarting server did not run the request.
                if error.code == "server_restarting" and e.headers.get("Retry-After") and restarts < RESTART_TRIES:
                    time.sleep(self.restart_wait)
                    restarts += 1
                    continue
                raise error from None

    def _json(self, method: str, path: str, body: Any = None) -> Any:
        return json.loads(self._send(method, path, body)[1])

    @staticmethod
    def _project(project_id: str, suffix: str = "") -> str:
        return f"/api/projects/{urllib.parse.quote(project_id, safe='')}{suffix}"

    # -- projects -----------------------------------------------------------
    def list_projects(self) -> list[Project]:
        return [Project.parse(p) for p in self._json("GET", "/api/projects")["projects"]]

    def create_project(self, name: str) -> Project:
        return Project.parse(self._json("POST", "/api/projects", {"name": name})["project"])

    def get_project(self, project_id: str) -> Project:
        return Project.parse(self._json("GET", self._project(project_id))["project"])

    def rename_project(self, project_id: str, name: str) -> Project:
        return Project.parse(self._json("PATCH", self._project(project_id), {"name": name})["project"])

    def delete_project(self, project_id: str) -> None:
        """Always raises: an agent token cannot delete a project.

        Only the person can, signed in on the site. Kept so that older code gets this
        answer instead of a missing method. Nothing is sent to the server.
        """
        raise CadError(403, "delete_on_site", "an agent token cannot delete a project",
                       "delete it on the site, signed in: https://cad.soheil-dev.ir")

    # -- the document -------------------------------------------------------
    def state(self, project_id: str) -> State:
        """The newest document with its build (waits while it is being built)."""
        return State.parse(self._json("GET", self._project(project_id, "/state")))

    def apply_changes(self, project_id: str, operations: Sequence[dict[str, Any]], *,
                      base_version: int | None = None) -> State:
        """All operations or none, one new version, one build. See `cadclient.ops`.

        With base_version the call fails (CadError code "version_conflict") if
        someone else edited in the meantime. A failing build is still saved:
        check `state.ok` and `state.errors`.
        """
        body: dict[str, Any] = {"ops": list(operations)}
        if base_version is not None:
            body["base_version"] = base_version
        return State.parse(self._json("POST", self._project(project_id, "/ops"), body))

    def wait_for_build(self, project_id: str, version: int | None = None, *, timeout: float | None = None) -> State:
        """Waits until at least `version` is built, e.g. one announced by another editor."""
        timeout = self.build_timeout if timeout is None else timeout
        deadline = time.monotonic() + timeout
        while True:
            state = self.state(project_id)
            unavailable = state.build.error and state.build.error.get("code") == "engine_unavailable"
            if not unavailable and not state.building and (version is None or state.version >= version):
                return state
            if time.monotonic() > deadline:
                raise TimeoutError(f"version {version} of {project_id} was not built within {timeout} s")
            time.sleep(1.0)

    def undo(self, project_id: str) -> State:
        return State.parse(self._json("POST", self._project(project_id, "/undo"), {}))

    def redo(self, project_id: str) -> State:
        return State.parse(self._json("POST", self._project(project_id, "/redo"), {}))

    def versions(self, project_id: str) -> list[dict[str, Any]]:
        return self._json("GET", self._project(project_id, "/versions"))["versions"]

    def restore(self, project_id: str, version: int) -> State:
        return State.parse(self._json("POST", self._project(project_id, "/restore"), {"version": version}))

    # -- results ------------------------------------------------------------
    def geometry(self, project_id: str) -> dict[str, list[dict[str, Any]]]:
        """Faces and edges with centres, normals, radii and the feature that made them."""
        return self._json("GET", self._project(project_id, "/geometry"))

    def render(self, project_id: str, view: str = "iso", *, width: int = 1000, height: int = 750,
               target: Sequence[float] | None = None, face: dict[str, Any] | None = None,
               edge: dict[str, Any] | None = None, zoom: float | None = None,
               section: dict[str, Any] | None = None) -> bytes:
        """A shaded PNG. view: iso, front, top, right, back, left or bottom.

        The whole part fills the picture. For a detail, centre it with one of
        `target` [x, y, z], `face` or `edge` (selectors) and magnify with `zoom`
        (0.1 to 50). `section` {"plane": "XY"|"XZ"|"YZ", "offset": mm, "flip": bool}
        cuts away the half facing the viewer, or the other one with flip.
        """
        fields: dict[str, Any] = {"view": view, "width": width, "height": height}
        options = {"target": target, "face": face, "edge": edge, "zoom": zoom, "section": section}
        fields.update({k: json.dumps(v, allow_nan=False) for k, v in options.items() if v is not None})
        query = urllib.parse.urlencode(fields)
        return self._send("GET", self._project(project_id, f"/render?{query}"))[1]

    def export(self, project_id: str, fmt: str) -> Export:
        """The file in memory together with its validation report.

        fmt: step, stl, 3mf, glb, brep, dxf, svg, json or solidworks.
        """
        path = self._project(project_id, f"/export/{urllib.parse.quote(fmt, safe='')}")
        for _ in range(3):
            headers, data = self._send("GET", path)
            version = int(headers["X-Version"])
            if headers.get("X-Export-Report"):
                report = json.loads(headers["X-Export-Report"])
            else:  # too long for a header
                report_headers, body = self._send("GET", path + "/report")
                if int(report_headers["X-Version"]) != version:
                    continue  # edited in between: take both again
                report = json.loads(body)
            name = _filename(headers.get("Content-Disposition", ""), f"part.{fmt}")
            return Export(name, headers.get("Content-Type", "application/octet-stream"), data, report, version)
        raise CadError(409, "version_conflict", "the project kept changing while it was exported")

    def export_to_file(self, project_id: str, fmt: str, path: str | Path = ".") -> Export:
        """Writes the export to `path` (a file, or a directory to use the server's name)."""
        result = self.export(project_id, fmt)
        target = Path(path)
        if target.is_dir():
            target = target / result.filename
        target.write_bytes(result.data)
        return replace(result, path=target)

    # -- tools of the MCP endpoint ------------------------------------------
    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Calls one of the platform's MCP tools and returns its structured answer.

        The methods below use it; it is public for tools this client has no method for.
        A tool's refusal raises CadError with the tool's `code` and `hint`.
        """
        body = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": arguments or {}}}
        restarts = 0
        while True:
            answer = self._json("POST", "/mcp", body)
            if "error" in answer:
                raise CadError(200, "rpc_error", str(answer["error"].get("message", "the call failed")))
            result = answer["result"]
            if not result.get("isError"):
                return result.get("structuredContent") or {}
            error = json.loads(result["content"][0]["text"])["error"]
            # Only a call the server says it did not run is repeated: one that was cut
            # off half way may have saved something.
            if (error["code"] == "server_restarting" and "not run" in error["message"]
                    and restarts < RESTART_TRIES):
                time.sleep(self.restart_wait)
                restarts += 1
                continue
            raise CadError(200, error["code"], error["message"], error.get("hint", ""))

    def call_until_done(self, name: str, arguments: dict[str, Any] | None = None, *,
                        timeout: float | None = None) -> dict[str, Any]:
        """`call_tool`, repeated with the same arguments while the answer is status "running".

        That is not a failure: the server is still working or the call is queued, and the
        same call joins it instead of starting it again.
        """
        deadline = time.monotonic() + (self.build_timeout if timeout is None else timeout)
        while True:
            answer = self.call_tool(name, arguments)
            if answer.get("status") != "running":
                return answer
            if time.monotonic() > deadline:
                raise TimeoutError(f"{name} was not finished in time")
            time.sleep(self.poll_interval)

    def _work(self, name: str, project_id: str, timeout: float | None, **arguments: Any) -> dict[str, Any]:
        given = {k: v for k, v in arguments.items() if v is not None}
        return self.call_until_done(name, {"project_id": project_id, **given}, timeout=timeout)

    # -- parts, numbers, checks ---------------------------------------------
    def find(self, project_id: str, what: str = "part", *, query: str | None = None, id: str | None = None,
             timeout: float | None = None, **options: Any) -> dict[str, Any]:
        """Searches (English or Persian) or, with `id`, describes one entry.

        what: "part", "calculation" or "design". Options: category, size, offset, limit.
        """
        return self._work("find", project_id, timeout, what=what, query=query, id=id, **options)

    def add(self, project_id: str, what: str = "part", *, timeout: float | None = None,
            **options: Any) -> dict[str, Any]:
        """Adds to the model as one undoable change. The options are the tool's arguments.

        One part: id, size, params and hole={"feature": ..., "all": True} or at + axis.
        One part at several places: places=[{"at": ..., "axis": ...}, ...].
        Many parts in one call: items=[{"id": ..., "size": ..., "at": ...}, ...]; read
        `failed_items`, because the others are added even when one is refused.
        """
        return self._work("add", project_id, timeout, what=what, **options)

    def calculate(self, project_id: str, id: str | None = None, inputs: dict[str, Any] | None = None, *,
                  timeout: float | None = None, **options: Any) -> Calculation:
        """Runs a calculator and stores it with the project. Inputs may carry units ("1.5 kN").

        Options: save_as, again. Read `verdict`: "fail", or "incomplete" (not a pass: say what is in
        `not_checked`). `ok` only says that it ran. Report `warnings` and `unconfirmed` too.
        """
        return self._work("calculate", project_id, timeout, id=id, inputs=inputs, **options)  # type: ignore[return-value]

    def check_model(self, project_id: str, what: str = "model", *, timeout: float | None = None,
                    **options: Any) -> CheckReport:
        """Checks the model (assertions, limits, ...). A `verdict` other than PASS is not a pass.

        The answer is a CheckReport for what="model"; other kinds have their own fields.
        Calculations stored with the project are judged too.
        """
        return self._work("check_model", project_id, timeout, what=what, **options)  # type: ignore[return-value]

    def make(self, project_id: str, what: str, *, timeout: float | None = None,
             **options: Any) -> dict[str, Any]:
        """Draws or lists from the model: what="drawing", "flat_pattern", "bom", "harness" or "mould"."""
        return self._work("make", project_id, timeout, what=what, **options)

    def upload_file(self, project_id: str, source: str | Path | bytes) -> str:
        """Stores a STEP file (a path, or its bytes) with the project and returns its file_id.

        The bytes go to a one-time upload address; the server takes up to 20 MB.
        """
        data = source if isinstance(source, bytes) else Path(source).read_bytes()
        url = self.call_tool("upload_file", {"project_id": project_id})["upload_url"]
        if not url.startswith(self.base_url + "/"):
            raise CadError(200, "bad_upload_url", "the upload address is not on the server")
        request = urllib.request.Request(url, data=data, method="POST",
                                         headers={"Content-Type": "application/octet-stream"})
        try:
            with _OPENER.open(request, timeout=max(self.timeout, 300)) as response:
                return json.loads(response.read())["file_id"]
        except urllib.error.HTTPError as e:
            raise _error(e.code, e.read()) from None

    def import_file(self, project_id: str, file_id: str, mode: str = "exact", *,
                    timeout: float | None = None) -> Imported:
        """Reads an uploaded STEP file, waiting until the server has finished.

        mode "exact" keeps the bodies as they are ("imported" features); "rebuild"
        tries to make an editable model and reports how far it got. Nothing is added
        to the project: pass `result.ops()` to `apply_changes` yourself.
        """
        deadline = time.monotonic() + (self.build_timeout if timeout is None else timeout)
        arguments = {"project_id": project_id, "file_id": file_id, "mode": mode}
        while True:
            answer = self.call_tool("import_file", arguments)
            if answer.get("status") == "done":
                return Imported(file_id, mode, answer.get("features") or [], answer.get("parameters") or [],
                                answer.get("report") or {})
            if answer.get("status") != "running":
                raise CadError(200, "import_failed", str(answer.get("error") or answer.get("status")))
            if time.monotonic() > deadline:
                raise TimeoutError(f"the import of {file_id} was not finished in time")
            time.sleep(3.0)

    def start_work(self, project_id: str, *, worker: str | None = None, part: str | None = None,
                   note: str | None = None) -> WorkSession:
        """Opens a work session. Use it as a context manager, or call `finish()`.

        With several agents on one project give each its own `worker` and `part`.
        """
        arguments = {"project_id": project_id, "worker": worker, "part": part, "note": note}
        answer = self.call_tool("start_work", {k: v for k, v in arguments.items() if v is not None})
        return WorkSession(self, project_id, answer["session_id"])

    # -- live ---------------------------------------------------------------
    def events(self, project_id: str, *, timeout: float | None = None) -> EventStream:
        """Live events of a project: "state", "building", "activity", "presence".

        Use as a context manager and iterate. The first "state" is the current
        one. Iteration ends when the server closes the stream (project deleted,
        token revoked, restart). `timeout` bounds the wait for each event.
        """
        try:
            from websockets.exceptions import InvalidStatus
            from websockets.sync.client import connect
        except ImportError as e:  # pragma: no cover
            raise ImportError("live events need the websockets package: pip install 'cadclient[live]'") from e
        scheme, _, rest = self.base_url.partition("://")
        url = f"{'wss' if scheme == 'https' else 'ws'}://{rest}{self._project(project_id, '/live')}"
        try:
            # Entered by hand: the stream outlives this function, EventStream closes it.
            socket = connect(url, additional_headers={"Authorization": f"Bearer {self._token}"},
                             max_size=None).__enter__()
        except InvalidStatus as e:
            raise _error(e.response.status_code, e.response.body or b"") from None
        return EventStream(socket, timeout)


class EventStream:
    def __init__(self, socket: Any, timeout: float | None):
        self._socket = socket
        self._timeout = timeout

    def __enter__(self) -> EventStream:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def close(self) -> None:
        self._socket.close()

    def __iter__(self) -> Iterator[dict[str, Any]]:
        from websockets.exceptions import ConnectionClosed

        while True:
            try:
                message = self._socket.recv(timeout=self._timeout)
            except ConnectionClosed:
                return
            yield json.loads(message)
