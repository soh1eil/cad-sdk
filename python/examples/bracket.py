"""Builds an L bracket, watches the live events, renders it and writes a STEP file.

    export CAD_MCP_URL=...        # your private link from the Agents page
    python examples/bracket.py [folder]
"""
import os
import sys
import threading
from pathlib import Path

from cadclient import Client, ops


def main() -> None:
    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

    project = client.create_project("L bracket")
    print("watch it being built:", project.url)

    stream = client.events(project.id)
    watcher = threading.Thread(
        target=lambda: [print("  event:", e["type"], e.get("version", "")) for e in stream], daemon=True)
    watcher.start()

    # One atomic change: parameters, profile and body build once.
    state = client.apply_changes(project.id, [
        ops.set_parameters(length=60, rise=50, t=6, width=40),
        ops.add_features(
            {"id": "profile", "type": "sketch", "plane": "XZ", "entities": [{
                "kind": "path", "start": [0, 0], "closed": True, "segments": [
                    {"to": ["length", 0]}, {"to": ["length", "t"]}, {"to": ["t", "t"]},
                    {"to": ["t", "rise"]}, {"to": [0, "rise"]}]}]},
            {"id": "body", "type": "extrude", "sketch": "profile", "distance": "width", "direction": "both"},
        ),
    ])
    state = client.wait_for_build(project.id, state.version)  # no-op unless still building
    assert state.ok, state.errors

    # Holes in the base plate (points are relative to the centre of the face) and a rounded corner.
    state = client.apply_changes(project.id, [ops.add_features(
        {"id": "holes", "type": "hole", "face": {"near": [33, 0, 6]}, "points": [[10, 10], [10, -10]],
         "d": 6, "through_all": True},
        {"id": "soften", "type": "fillet", "edges": {"near": [[6, 0, 6]]}, "radius": 4},
    )], base_version=state.version)
    state = client.wait_for_build(project.id, state.version)
    assert state.ok, state.errors
    print(f"volume {state.build.props['volume_mm3']:.0f} mm3, faces {state.build.props['faces']}")

    (out / "bracket.png").write_bytes(client.render(project.id, "iso"))
    export = client.export_to_file(project.id, "step", out)
    print("wrote", export.path, "- report:", export.report)
    stream.close()
    watcher.join(timeout=5)


if __name__ == "__main__":
    main()
