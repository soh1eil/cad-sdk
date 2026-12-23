"""Turns a STEP file into an editable part and says how much of it really is editable.

    export CAD_MCP_URL=...        # your private link from the Agents page
    python examples/step_to_part.py [file.step] [--save part.json] [--delete]

It uploads the file, asks for the exact bodies and for a rebuild, builds both and
compares the volumes. The project keeps the rebuilt model.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from cadclient import Client, ops

HERE = Path(__file__).parent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", nargs="?", default=HERE / "12-step-to-editable" / "boss-plate.step")
    parser.add_argument("--save", help="write the rebuilt document here")
    parser.add_argument("--delete", action="store_true", help="delete the project afterwards")
    args = parser.parse_args()

    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    project = client.create_project(f"from {Path(args.file).name}"[:60])
    try:
        file_id = client.upload_file(project.id, args.file)

        def build(mode):
            imported = client.import_file(project.id, file_id, mode)  # waits; a rebuild can take minutes
            state = client.apply_changes(project.id, [ops.set_document(imported.document())])
            state = client.wait_for_build(project.id, state.version)
            if not state.ok:
                raise SystemExit(f"{mode}: {state.errors}")
            return imported, state.build.props["volume_mm3"]

        _, exact_volume = build("exact")
        rebuilt, volume = build("rebuild")
        for body in rebuilt.report.get("bodies", []):
            print(f"body {body.get('name')}: {body['status']}, {body['editable_faces']} of {body['faces']} faces "
                  f"editable ({body['editable_face_share']:.0%})")
        print("features:", ", ".join(f["type"] for f in rebuilt.features))
        print("parameters:", ", ".join(f"{p['name']}={p['value']}" for p in rebuilt.parameters))
        print(f"volume: exact {exact_volume:.1f} mm3, rebuilt {volume:.1f} mm3")
        if args.save:
            Path(args.save).write_text(json.dumps(rebuilt.document(), ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
        if not args.delete:
            print("watch it:", project.url)
    finally:
        if args.delete:
            client.delete_project(project.id)


if __name__ == "__main__":
    main()
