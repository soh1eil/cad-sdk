"""Writes part.json: a planetary gear set, ring fixed, sun in, carrier out, 4 : 1.

Six bodies: ring, sun, three planets and the carrier with its pins and output shaft.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import gears  # noqa: E402

MODULE = 1.5
SUN = PLANET = 18
RING = SUN + 2 * PLANET
PLANETS = 3
assert (SUN + RING) % PLANETS == 0, "the planets cannot be spaced evenly"

centre = MODULE * (SUN + PLANET) / 2  # sun axis to planet axis


def around(k: int) -> tuple[float, float, float]:
    angle = 360 * k / PLANETS
    return angle, centre * math.cos(math.radians(angle)), centre * math.sin(math.radians(angle))


def planet_phase(beta: float) -> float:
    """Where tooth 0 of the planet at angle `beta` points, so that it meshes with the sun."""
    pitch = 360 / PLANET
    u = (beta / (360 / SUN)) % 1  # the sun has a tooth at 0 degrees
    return (beta + 180 - (0.5 - u) * pitch) % pitch


def ring_phase() -> float:
    """Where the ring's tooth space 0 points, so that it meshes with the planet at 0 degrees."""
    w = ((0 - planet_phase(0)) / (360 / PLANET)) % 1
    return (0 - w * (360 / RING)) % (360 / RING)


def circle(x, y, d, mode="add"):
    return {"kind": "circle", "at": [x, y], "d": d, "mode": mode}


def body(name: str, plane, distance, entities: list, operation="new") -> list:
    return [{"id": f"{name}_sk", "type": "sketch", "plane": plane, "entities": entities},
            {"id": name, "type": "extrude", "sketch": f"{name}_sk", "distance": distance, "operation": operation}]


space = gears.outline(RING, MODULE, phase=ring_phase(), backlash=-0.15, addendum=1.25, dedendum=1.0)
# The 216 segments of the ring are cut out as two halves, which keeps each path short.
segments = space["segments"]
half = len(segments) // 2
halves = [
    {"kind": "path", "start": start, "segments": [*part, {"to": [0, 0]}], "closed": True, "mode": "subtract"}
    for start, part in ((space["start"], segments[:half]), (segments[half - 1]["to"], segments[half:]))
]
features = body("ring", "XY", "width", [circle(0, 0, "ring_od"), *halves])
features += body("sun", "XY", "width", [gears.outline(SUN, MODULE), circle(0, 0, "sun_bore", "subtract")])
for k in range(PLANETS):
    beta, x, y = around(k)
    features += body(f"planet{k + 1}", "XY", "width", [
        gears.outline(PLANET, MODULE, phase=planet_phase(beta), at=(x, y)),
        circle(round(x, 4), round(y, 4), "pin_d + 0.3", "subtract"),
    ])

below = {"base": "XY", "offset": "-gap - plate"}
features += body("carrier", below, "plate", [circle(0, 0, 2 * centre + 12)])
features += body("pins", {"base": "XY", "offset": "-gap"}, "gap + width",
                 [circle(round(x, 4), round(y, 4), "pin_d") for _, x, y in map(around, range(PLANETS))], "add")
features.append({"id": "out_sk", "type": "sketch", "plane": below, "entities": [circle(0, 0, "out_d")]})
features.append({"id": "output", "type": "extrude", "sketch": "out_sk", "distance": 16, "direction": "reverse"})
features.append({"id": "flange_holes_sk", "type": "sketch", "plane": "XY", "entities": [
    circle(round(46.5 * math.cos(math.radians(a)), 4), round(46.5 * math.sin(math.radians(a)), 4), 4.5)
    for a in range(30, 390, 60)]})
features.append({"id": "flange_holes", "type": "extrude", "sketch": "flange_holes_sk", "through_all": True,
                 "operation": "cut"})

document = {
    "schema": 1,
    "units": "mm",
    "parameters": [
        {"name": "width", "value": 10, "label": "پهنای دنده"},
        {"name": "ring_od", "value": 102, "label": "قطر بیرونی رینگ"},
        {"name": "sun_bore", "value": 8, "label": "سوراخ محور ورودی"},
        {"name": "pin_d", "value": 6, "label": "قطر پین سیاره"},
        {"name": "plate", "value": 5, "label": "ضخامت حامل"},
        {"name": "gap", "value": 1, "label": "فاصله حامل از دنده"},
        {"name": "out_d", "value": 12, "label": "قطر شفت خروجی"},
    ],
    "features": features,
}
(HERE / "part.json").write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
