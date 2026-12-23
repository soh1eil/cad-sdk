"""A small gearbox input shaft: bolted gear wheel, bearings, key and the calculations.

    export CAD_MCP_URL=...        # your private link from the Agents page
    python examples/gear_shaft.py [--picture out.png] [--delete]

The shaft and the wheel are ordinary features; screws, washers, nuts, bearings and the
key come from the platform's part library (`add`); every strength number comes from
`calculate`, and `check_model` looks at the result. The loads and material values
below are assumptions for the example: put your own.
"""
from __future__ import annotations

import argparse
import math
import os
from pathlib import Path

from cadclient import Client, ops

# -- assumed duty and material ------------------------------------------------
TORQUE = 40.0                        # N*m
SPEED = 960.0                        # rpm
SUT, SY = "570 MPa", "310 MPa"       # medium carbon steel, check your own grade
BEARING_C = "12.8 kN"                # take it from your bearing maker's catalogue

# -- geometry (mm) ------------------------------------------------------------
# Shaft steps from the output end, as (length, diameter): keyed end, bearing seat,
# shoulder, flange, wheel register, shoulder, bearing seat.
STEPS = [(30, 18), (14, 20), (2, 26), (10, 84), (14, 32), (2, 26), (14, 20)]
MODULE, TEETH = 3, 40
FACE = 14                            # width of the wheel
BOLTS, BOLT_CIRCLE = 6, 64


def around(x: float, axis: str) -> list[dict]:
    """The bolt positions on the pitch circle at this x."""
    r = BOLT_CIRCLE / 2
    return [{"at": [x, round(r * math.cos(a), 3), round(r * math.sin(a), 3)], "axis": axis}
            for a in (2 * math.pi * i / BOLTS for i in range(BOLTS))]


def features() -> list[dict]:
    outline, x = [], 0
    for length, diameter in STEPS:
        outline += [{"to": [x, diameter / 2]}, {"to": [x + length, diameter / 2]}]
        x += length
    outline.append({"to": [x, 0]})
    flange = sum(length for length, _ in STEPS[:3])
    wheel = flange + STEPS[3][0]
    return [
        {"id": "shaft_sk", "type": "sketch", "plane": "XY",
         "entities": [{"kind": "path", "start": [0, 0], "segments": outline, "closed": True}]},
        {"id": "shaft", "type": "revolve", "name": "Input shaft", "sketch": "shaft_sk", "axis": "X",
         "operation": "new"},
        # Keyway 6 wide, 3.5 deep, for a 6x6 key 22 long.
        {"id": "key_sk", "type": "sketch", "plane": {"base": "XY", "offset": 5.5},
         "entities": [{"kind": "slot", "at": [15, 0], "length": 16, "d": 6}]},
        {"id": "keyway", "type": "extrude", "sketch": "key_sk", "distance": 5, "operation": "cut"},
        {"id": "wheel", "type": "gear", "name": "Gear wheel", "module": MODULE, "teeth": TEETH, "width": FACE,
         "bore": STEPS[4][1], "plane": {"base": "YZ", "offset": wheel}, "operation": "new", "color": "#d9a520"},
        # One hole feature through the wheel and the flange.
        {"id": "bolt_holes", "type": "hole", "name": "Bolt holes", "face": {"near": [wheel + FACE, 45, 0]},
         "points": [p["at"][1:] for p in around(0, "+X")], "d": 9, "through_all": True},
    ]


def calculations() -> list[tuple[str, str, dict]]:
    # Radial load of the wheel (spur gear, 20 degrees) and how the two bearings share it.
    force = 2 * TORQUE / (MODULE * TEETH / 1000) / math.cos(math.radians(20))
    left, right, middle = 37, 79, 63                  # bearing centres and wheel centre, x
    reaction = force * (middle - left) / (right - left)
    moment = (force - reaction) * (middle - left) / 1000
    torque = f"{TORQUE} N*m"
    return [
        ("output end, torsion", "shaft_combined_stress",
         {"d": "18 mm", "torque": torque, "yield_strength": SY, "length": "30 mm"}),
        ("fatigue at the bearing seat", "shaft_fatigue",
         {"d": "20 mm", "Sut": SUT, "Sy": SY, "Ma": f"{moment:.1f} N*m", "Tm": torque, "Kf": 1.6, "Kfs": 1.4}),
        ("key", "key_stress",
         {"torque": torque, "d": "18 mm", "width": "6 mm", "height": "6 mm", "length": "16 mm",
          "allowable_shear": "90 MPa", "allowable_bearing": "100 MPa"}),
        ("bolts in shear", "bolt_shear",
         {"force": f"{TORQUE / (BOLT_CIRCLE / 2000):.0f} N", "d": "8 mm", "bolts": BOLTS, "property_class": "8.8",
          "plate_thickness": f"{STEPS[3][0]} mm", "plate_yield": SY}),
        ("bolt preload", "bolt_preload", {"d": "8 mm", "property_class": "8.8"}),
        ("bearing life", "bearing_life",
         {"C": BEARING_C, "Fr": f"{reaction:.0f} N", "speed": f"{SPEED:g} rpm"}),
    ]


def show(title: str, calculator: str, answer: dict) -> str:
    """Prints one calculation and returns its verdict. Only "pass" is a pass."""
    verdict = answer["verdict"]
    results = ", ".join(f"{k}={v}" for k, v in answer["results"].items() if not str(v).startswith("None"))
    print(f"\n{title} ({calculator}): {verdict.upper()}")
    print(f"  {results}")
    for check in answer["checks"]:
        if check.get("status") == "not_checked":  # ok is false here too, but nothing failed
            continue
        factor = check.get("safety_factor")
        print(f"  {check['name']}: {'within limit' if check['ok'] else 'FAILED'}"
              + (f", safety factor {factor:.2f}" if factor is not None else ""))
    if answer["not_checked"]:
        print("  NOT CHECKED:", "; ".join(answer["not_checked"]))
    for warning in answer["warnings"]:
        print("  warning:", warning)
    return verdict


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--picture", help="save a picture of the result here")
    parser.add_argument("--delete", action="store_true", help="delete the project afterwards")
    args = parser.parse_args()

    client = Client.from_mcp_url(os.environ["CAD_MCP_URL"])
    project = client.create_project("gearbox input shaft")
    try:
        if not args.delete:
            print("watch it:", project.url)
        state = client.apply_changes(project.id, [ops.add_features(*features())])
        state = client.wait_for_build(project.id, state.version)
        if not state.ok:
            raise SystemExit(f"build failed: {state.errors}")

        # Many parts in one call: the screws seat themselves in the holes.
        added = client.add(project.id, "part", items=[
            {"id": "iso4762_socket_head", "size": "M8", "params": {"L": 35},
             "hole": {"feature": "bolt_holes", "all": True}},
            {"id": "deep_groove_ball_bearing", "size": "6204", "at": [30, 0, 0], "axis": "+X"},
            {"id": "deep_groove_ball_bearing", "size": "6204", "at": [72, 0, 0], "axis": "+X"},
            {"id": "din6885a_parallel_key", "size": "6x6", "params": {"L": 22}, "at": [15, 0, 5.5], "axis": "+Z"},
        ])
        for item in added["items"]:
            note = "" if item.get("confirmed", True) else "  (dimensions from one source: check them)"
            print("added:", item.get("added") or item, note)
        if added["failed_items"]:
            raise SystemExit("some parts were not added")

        # One part at many places. The nuts go on the face the washers report.
        washers = client.add(project.id, "part", id="iso7089_plain_washer", size="M8", places=around(46, "-X"))
        seat = washers["ports"]["face"]["point"][0]
        nuts = client.add(project.id, "part", id="iso4032_hex_nut", size="M8", places=around(seat, "-X"))
        print("added:", washers["added"])
        print("added:", nuts["added"])

        verdicts = {}
        for title, calculator, inputs in calculations():
            answer = client.calculate(project.id, calculator, inputs, save_as=title)
            verdicts[title] = show(title, calculator, answer)
            if verdicts[title] not in ("pass", "incomplete"):
                raise SystemExit(f"\nSTOPPED: the calculation '{title}' did not hold. Change the design or the loads.")
        passed = sum(v == "pass" for v in verdicts.values())
        print(f"\ncalculations: {passed} pass, {len(verdicts) - passed} incomplete (incomplete is not a pass)")

        client.call_tool("set_material", {"project_id": project.id, "materials": {"*": "steel_1045"}})
        report = client.check_model(project.id, assertions=["interference = 0", f"holes d 9 = {2 * BOLTS}"])
        print(f"\ncheck_model: {report['verdict']}")
        for assertion in report["assertions"]:
            print(f"  {assertion['assertion']}: {'holds' if assertion['ok'] else 'FAILS'}")
        for problem in report["problems"]["items"]:
            print(f"  {problem['severity']}: {problem['message']}")
        for skipped in report["not_checked"]:
            print("  NOT CHECKED:", skipped)
        if report["verdict"] == "FAIL":
            raise SystemExit("\nSTOPPED: the model check failed.")
        if report["verdict"] != "PASS":
            print("This is not a pass: tell the person what is listed as not checked.")

        state = client.wait_for_build(project.id)
        props = state.build.props
        print(f"\n{props['solids']} bodies, {props['volume_mm3']:.0f} mm3")
        if args.picture:
            Path(args.picture).write_bytes(client.render(project.id, "iso"))
    finally:
        if args.delete:
            client.delete_project(project.id)


if __name__ == "__main__":
    main()
