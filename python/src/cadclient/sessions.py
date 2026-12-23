"""Work sessions: how several agents or programs build one project without overwriting each other."""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any

from . import ops
from .models import State

if TYPE_CHECKING:
    from .client import Client


class WorkSession:
    """Changes made through a session belong to its part.

    Another session's part is refused (CadError code "part_owned") unless force=True.
    If the person watching stops the agents, calls fail with code "stopped_by_user".
    The plain `Client.apply_changes` does not belong to any session, so use the
    methods here while a session is open. A session ends on `finish()` or after
    90 seconds without a call or a running build.
    """

    def __init__(self, client: Client, project_id: str, session_id: str):
        self.client = client
        self.project_id = project_id
        self.id = session_id

    def __enter__(self) -> WorkSession:
        return self

    def __exit__(self, exc_type: Any, *exc: Any) -> None:
        try:
            self.finish()
        except Exception:
            if exc_type is None:
                raise

    def _change(self, tool: str, arguments: dict[str, Any], force: bool) -> State:
        arguments = {"project_id": self.project_id, "session_id": self.id, **arguments}
        if force:
            arguments["force"] = True
        answer = self.client.call_tool(tool, arguments)
        return self.client.wait_for_build(self.project_id, answer.get("version"))

    def apply_changes(self, operations: Sequence[dict[str, Any]], *, force: bool = False) -> State:
        return self._change("apply_changes", {"ops": list(operations)}, force)

    def add_features(self, *features: dict[str, Any], after: str | None = None, force: bool = False) -> State:
        return self.apply_changes([ops.add_features(*features, after=after)], force=force)

    def undo(self) -> State:
        """Takes back this session's own last change."""
        return self._change("undo", {}, False)

    def finish(self, summary: str | None = None) -> None:
        arguments = {"project_id": self.project_id, "session_id": self.id}
        if summary:
            arguments["summary"] = summary
        self.client.call_tool("finish_work", arguments)
