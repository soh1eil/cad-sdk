"""Optional test against the real platform: set CAD_MCP_URL to your private link.

An agent token cannot delete projects, so each test keeps one project of its own, reuses it
on the next run and empties it first.
"""
import os
from pathlib import Path

import pytest

from cadclient import Client, ops

pytestmark = pytest.mark.skipif(not os.environ.get("CAD_MCP_URL"), reason="CAD_MCP_URL is not set")


EMPTY = {"schema": 1, "units": "mm", "parameters": [], "features": []}


def scratch_project(client, name):
    project = next((p for p in client.list_projects() if p.name == name), None) or client.create_project(name)
    client.apply_changes(project.id, [ops.set_document(EMPTY)])
    return project


def test_build_render_export(tmp_path):
    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    project = scratch_project(client, "sdk live test")
    state = client.apply_changes(project.id, [
        ops.set_parameters(w=80),
        ops.add_features(
            {"id": "sk", "type": "sketch", "plane": "XY", "entities": [{"kind": "rect", "w": "w", "h": 40}]},
            {"id": "body", "type": "extrude", "sketch": "sk", "distance": 8}),
    ])
    state = client.wait_for_build(project.id, state.version)
    assert state.ok, state.errors
    assert state.build.props["solids"] == 1
    assert state.build.props["bbox"]["size"] == pytest.approx([80, 40, 8])
    assert client.render(project.id, width=320, height=240).startswith(b"\x89PNG")
    export = client.export_to_file(project.id, "step", tmp_path)
    assert export.report["ok"] and export.path.read_bytes().startswith(b"ISO-10303-21")


def test_upload_import_and_session():
    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    step = Path(__file__).resolve().parents[2] / "examples" / "12-step-to-editable" / "boss-plate.step"
    project = scratch_project(client, "sdk live test: import")
    result = client.import_file(project.id, client.upload_file(project.id, step))
    with client.start_work(project.id, worker="test", part="plate") as session:
        state = session.apply_changes(result.ops())
    assert state.ok, state.errors
    assert state.build.props["volume_mm3"] == pytest.approx(59914.8, abs=1)
