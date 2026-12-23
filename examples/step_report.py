"""Builds a part, checks it, and saves its STEP file together with the validation report.

    export CAD_MCP_URL=...        # your private link from the Agents page
    python examples/step_report.py [example folder] [--out DIR] [--delete]

The platform reads every exported STEP file back and compares it with the model; the
report says what came out of that. It does not say that a commercial CAD program
opens the file: that has not been tried.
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
    parser.add_argument("name", nargs="?", default="06-bearing-housing", help="an example folder with a part.json")
    parser.add_argument("--out", default="build-out", help="where to write the files")
    parser.add_argument("--delete", action="store_true", help="delete the project afterwards")
    args = parser.parse_args()

    document = json.loads((HERE / args.name / "part.json").read_text(encoding="utf-8"))
    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    project = client.create_project(f"step report {args.name}")
    try:
        state = client.apply_changes(project.id, [ops.set_document(document)])
        state = client.wait_for_build(project.id, state.version)
        if not state.ok:
            raise SystemExit(f"build failed: {state.errors}")

        check = client.check_model(project.id)
        print(f"check_model: {check['verdict']}")
        for problem in check["problems"]["items"]:
            print(f"  {problem['severity']}: {problem['message']}")
        for skipped in check["not_checked"]:
            print("  NOT CHECKED:", skipped)
        if check["verdict"] == "FAIL":
            raise SystemExit("STOPPED: the model check failed, so nothing was exported.")
        if check["verdict"] != "PASS":
            print("This is not a pass: tell the person what is listed as not checked.")

        step = client.export(project.id, "step")
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{args.name}.step").write_bytes(step.data)
        report = {"model_version": step.version, "size_bytes": len(step.data), **step.report}
        (out / f"{args.name}.report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for key in ("schema", "units", "solids", "volume_mm3", "volume_error", "area_error", "reimported",
                    "valid", "tested_in_solidworks", "warnings", "ok"):
            print(f"  {key}: {step.report.get(key)}")
        print(f"written to {out}/")
        if not args.delete:
            print("watch it:", project.url)
        if not step.report.get("ok"):
            raise SystemExit("the exported file did not pass the platform's re-import check")
    finally:
        if args.delete:
            client.delete_project(project.id)


if __name__ == "__main__":
    main()
