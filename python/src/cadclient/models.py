"""What the server answers, as dataclasses."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypedDict


@dataclass(frozen=True)
class Project:
    id: str
    name: str
    version: int
    url: str
    """Page where a signed-in person watches the part."""
    updated_at: int
    thumbnail: str | None
    """Path of a small picture, or None while there is no solid."""

    @classmethod
    def parse(cls, data: dict[str, Any]) -> Project:
        return cls(data["id"], data["name"], data["version"], data["url"], data["updated_at"], data.get("thumbnail"))


@dataclass(frozen=True)
class FeatureStatus:
    id: str
    status: str
    """"ok", "error", "suppressed" or "skipped"."""
    error: dict[str, str] | None
    """{"code", "message", "hint"} when status is "error"."""


@dataclass(frozen=True)
class Build:
    ok: bool
    features: list[FeatureStatus]
    props: dict[str, Any] | None
    """volume_mm3, area_mm2, bbox, solids, faces, edges, center_of_mass, valid."""
    error: dict[str, str] | None
    """Set when the build as a whole failed (timeout, crash, memory)."""
    status: str = "done"
    """"running": still building. Not a failure; the rest describes the last completed build."""
    progress: dict[str, Any] | None = None


@dataclass(frozen=True)
class State:
    project_id: str
    name: str
    version: int
    doc: dict[str, Any]
    build: Build
    can_undo: bool
    can_redo: bool

    @property
    def ok(self) -> bool:
        return self.build.ok

    @property
    def building(self) -> bool:
        return self.build.status == "running"

    @property
    def errors(self) -> list[str]:
        """Readable reasons for a failed build."""
        found = [f"{f.id}: {f.error['message']} ({f.error.get('hint', '')})" for f in self.build.features if f.error]
        if self.build.error and not found:
            found.append(self.build.error["message"])
        return found

    @classmethod
    def parse(cls, data: dict[str, Any]) -> State:
        build = data["build"]
        features = [FeatureStatus(f["id"], f["status"], f.get("error")) for f in build.get("features") or []]
        return cls(data["project"]["id"], data["project"]["name"], data["version"], data["doc"],
                   Build(build["ok"], features, build.get("props"), build.get("error"),
                         build.get("status", "done"), build.get("progress")),
                   data["can_undo"], data["can_redo"])


@dataclass(frozen=True)
class Imported:
    """What `Client.import_file` read from a STEP file."""

    file_id: str
    mode: str
    features: list[dict[str, Any]]
    parameters: list[dict[str, Any]]
    report: dict[str, Any]
    """For "rebuild", report["bodies"] says per body what is editable: "status",
    "editable_faces", "faces", "editable_face_share"."""

    def ops(self) -> list[dict[str, Any]]:
        """Operations for `apply_changes` that add the result to a project."""
        parameters = [{"op": "set_parameters", "parameters": self.parameters}] if self.parameters else []
        return [*parameters, {"op": "add_features", "features": self.features}]

    def document(self) -> dict[str, Any]:
        """The result as a document of its own, for `ops.set_document`."""
        return {"schema": 1, "units": "mm", "parameters": self.parameters, "features": self.features}


@dataclass(frozen=True)
class Export:
    filename: str
    mime: str
    data: bytes
    report: dict[str, Any]
    """Validation of the written file; report["ok"] is False when it must not be trusted."""
    version: int
    path: Path | None = None


class _NotRun(TypedDict, total=False):
    status: str
    """"not_checked" when the check did not run; `reason` says why."""
    reason: str


class CalculationCheck(_NotRun):
    name: str
    ok: bool
    """False both for a failed check and for one that did not run: read `status`."""
    value: float | None
    limit: float | None
    safety_factor: float | None


class Calculation(TypedDict):
    """What `calculate` answers (the fields a caller has to read)."""

    ok: bool
    """The calculator ran. It does NOT mean that the part passed: read `verdict`."""
    verdict: str
    """"pass", "fail" or "incomplete". Incomplete is not a pass."""
    not_checked: list[str]
    checks: list[CalculationCheck]
    failed_checks: int
    results: dict[str, Any]
    warnings: list[str]
    assumptions: list[str]
    unconfirmed: list[str]


class CheckReport(TypedDict):
    """What `check_model` answers for what="model"."""

    verdict: str
    """"PASS", "PARTIAL" (something was not checked: not a pass) or "FAIL"."""
    summary: str
    checked: list[str]
    not_checked: list[str]
    assertions: list[dict[str, Any]]
    problems: dict[str, Any]
    """{"total", "offset", "items": [{"severity", "code", "message", ...}]}"""
