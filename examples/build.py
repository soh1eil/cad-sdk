"""Builds example parts on the live platform with the Python SDK and checks them.

    export CAD_MCP_URL=...              # your private link from the Agents page
    python examples/build.py 03-pipe-flange            # one example, keeps the project
    python examples/build.py --all --delete            # every example, then clean up

Writes picture.png into the example's folder with --picture.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from cadclient import Client, ops

HERE = Path(__file__).parent


def build(client: Client, folder: Path, args: argparse.Namespace) -> bool:
    document = json.loads((folder / "part.json").read_text(encoding="utf-8"))
    project = client.create_project(f"example {folder.name}")
    try:
        state = client.apply_changes(project.id, [ops.set_document(document)])
        if state.building:  # not a failure: a heavy part takes a while
            state = client.wait_for_build(project.id, state.version)
        if not state.ok:
            print(f"{folder.name}: FAILED {state.errors}")
            return False
        props = state.build.props
        step = client.export(project.id, "step")
        size = " x ".join(f"{v:g}" for v in (round(s, 2) for s in props["bbox"]["size"]))
        print(f"{folder.name}: ok, {props['solids']} bodies, {size} mm, {props['volume_mm3']:.0f} mm3, "
              f"valid={props['valid']}, step_ok={step.report.get('ok')}")
        if args.picture:
            (folder / "picture.png").write_bytes(client.render(project.id, "iso"))
        if args.step:
            Path(args.step).mkdir(parents=True, exist_ok=True)
            (Path(args.step) / f"{folder.name}.step").write_bytes(step.data)
        if not args.delete:
            print("  watch it:", project.url)
        return bool(step.report.get("ok"))
    finally:
        if args.delete:
            client.delete_project(project.id)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("names", nargs="*", help="example folder names, e.g. 03-pipe-flange")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--delete", action="store_true", help="delete the project afterwards")
    parser.add_argument("--picture", action="store_true", help="save picture.png")
    parser.add_argument("--step", metavar="DIR", help="also save the STEP files here")
    args = parser.parse_args()
    folders = sorted(p.parent for p in HERE.glob("*/part.json")) if args.all else [HERE / n for n in args.names]
    if not folders:
        parser.error("name at least one example, or use --all")
    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    results = [build(client, folder, args) for folder in folders]
    raise SystemExit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
