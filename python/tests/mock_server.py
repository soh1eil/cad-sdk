"""A very small stand-in for the platform's REST API, for offline tests.

It does no geometry: a build "succeeds" unless a feature has "mock_error", and
pictures and files are fixed bytes. It only checks that the client sends the right
requests and reads the answers correctly.
"""
from __future__ import annotations

import copy
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "cad_mock-token"
PNG = b"\x89PNG\r\n\x1a\nmock"
STEP = b"ISO-10303-21;\nmock\n"


class Mock:
    def __init__(self) -> None:
        self.projects: dict[str, dict] = {}
        self.requests: list[tuple[str, str]] = []
        self.rate_limit_next = 0
        self.long_report = False
        self.busy = 0  # how many answers still say "building"
        self._count = 0

    def create(self, name: str) -> dict:
        self._count += 1
        pid = f"p_{self._count}"
        doc = {"schema": 1, "units": "mm", "parameters": [], "features": []}
        self.projects[pid] = {"id": pid, "name": name, "version": 1, "history": [doc], "redo": []}
        return self.projects[pid]

    @staticmethod
    def public(p: dict) -> dict:
        return {"id": p["id"], "name": p["name"], "version": p["version"],
                "url": f"https://example.invalid/p/{p['id']}", "updated_at": 0, "thumbnail": None}

    def state(self, p: dict) -> dict:
        doc = p["history"][-1]
        features = [{"id": f["id"], "status": "error" if "mock_error" in f else "ok", "ms": 1,
                     "error": {"code": "mock", "message": f["mock_error"], "hint": "fix it"} if "mock_error" in f else None}
                    for f in doc["features"]]
        ok = all(f["status"] == "ok" for f in features)
        running = {}
        if self.busy:
            self.busy -= 1
            running = {"status": "running", "progress": {"index": 1, "total": 2, "feature": None, "name": None}}
        return {"project": {"id": p["id"], "name": p["name"]}, "version": p["version"], "doc": doc,
                "build": {"ok": ok, "features": features, "props": {"solids": 1 if features else 0}, **running},
                "can_undo": len(p["history"]) > 1, "can_redo": bool(p["redo"])}

    def apply(self, p: dict, ops: list[dict]) -> None:
        doc = copy.deepcopy(p["history"][-1])
        for op in ops:
            kind = op["op"]
            ids = [f["id"] for f in doc["features"]]
            if kind == "set_parameters":
                values = {x["name"]: x for x in doc["parameters"]}
                values.update({x["name"]: x for x in op["parameters"]})
                doc["parameters"] = list(values.values())
            elif kind == "add_features":
                at = ids.index(op["after"]) + 1 if op.get("after") else len(ids)
                doc["features"][at:at] = op["features"]
            elif kind == "set_document":
                doc = op["doc"]
            elif kind in ("update_feature", "delete_features"):
                wanted = [op["id"]] if kind == "update_feature" else op["ids"]
                if set(wanted) - set(ids):
                    raise KeyError(", ".join(ids))
                if kind == "update_feature":
                    doc["features"][ids.index(op["id"])].update(op["changes"])
                else:
                    doc["features"] = [f for f in doc["features"] if f["id"] not in wanted]
        p["history"].append(doc)
        p["redo"] = []
        p["version"] += 1


class Handler(BaseHTTPRequestHandler):
    mock: Mock

    def log_message(self, *args) -> None:
        pass

    def reply(self, status: int, body, headers: dict | None = None) -> None:
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(status)
        for name, value in {"Content-Length": str(len(data)), **(headers or {})}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def fail(self, status: int, code: str, message: str, hint: str = "") -> None:
        self.reply(status, {"error": {"code": code, "message": message, "hint": hint}})

    def handle_any(self) -> None:
        mock = self.mock
        url = urllib.parse.urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(length)) if length else {}
        mock.requests.append((self.command, self.path))
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            return self.fail(401, "unauthorized", "unknown or revoked token")
        if mock.rate_limit_next:
            mock.rate_limit_next -= 1
            return self.reply(429, {"error": {"code": "rate_limited", "message": "slow down"}}, {"Retry-After": "0.05"})
        parts = url.path.strip("/").split("/")[1:]  # after "api"
        if parts == ["projects"]:
            if self.command == "GET":
                return self.reply(200, {"projects": [mock.public(p) for p in mock.projects.values()]})
            return self.reply(200, {"project": mock.public(mock.create(body["name"]))})
        p = mock.projects.get(parts[1])
        if p is None:
            return self.fail(404, "not_found", "no such project")
        action = "/".join(parts[2:])
        if mock.busy and (action in ("geometry", "render") or action.startswith("export/")):
            mock.busy -= 1
            return self.reply(202, {"build": "running", "version": p["version"]}, {"Retry-After": "0.05"})
        if not action:
            if self.command == "DELETE":
                del mock.projects[p["id"]]
                return self.reply(200, {"ok": True})
            if self.command == "PATCH":
                p["name"] = body["name"]
            return self.reply(200, {"project": mock.public(p)})
        if action == "ops":
            if body.get("base_version") not in (None, p["version"]):
                return self.fail(409, "version_conflict", "the project changed")
            try:
                mock.apply(p, body["ops"])
            except KeyError as e:
                return self.fail(400, "invalid", "no such feature", f"features: {e.args[0]}")
        elif action in ("undo", "redo"):
            source, target = (p["history"], p["redo"]) if action == "undo" else (p["redo"], p["history"])
            target.append(source.pop())
            p["version"] += 1
        elif action == "versions":
            return self.reply(200, {"versions": [{"version": n + 1} for n in range(len(p["history"]))]})
        elif action == "restore":
            p["history"].append(p["history"][body["version"] - 1])
            p["version"] += 1
        elif action == "geometry":
            return self.reply(200, {"faces": [], "edges": []})
        elif action == "render":
            return self.reply(200, PNG, {"Content-Type": "image/png"})
        elif action.startswith("export/"):
            fmt = parts[3]
            report = {"ok": True, "reimported": True}
            headers = {"X-Version": str(p["version"])}
            if action.endswith("/report"):
                return self.reply(200, report, headers)
            if not mock.long_report:
                headers["X-Export-Report"] = json.dumps(report)
            # A hostile file name must not escape the target folder.
            headers["Content-Disposition"] = f"attachment; filename*=UTF-8''..%2F{urllib.parse.quote(p['name'])}.{fmt}"
            return self.reply(200, STEP, headers)
        elif action != "state":
            return self.fail(404, "not_found", "no such path")
        return self.reply(200, mock.state(p))

    do_GET = do_POST = do_PATCH = do_DELETE = handle_any


def start() -> tuple[Mock, str, ThreadingHTTPServer]:
    mock = Mock()
    handler = type("BoundHandler", (Handler,), {"mock": mock})
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return mock, f"http://127.0.0.1:{server.server_address[1]}", server
