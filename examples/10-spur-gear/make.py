"""Writes part.json: a spur gear with a hub, a bore and a keyway.

Change MODULE or TEETH and run `python make.py` again.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
import gears  # noqa: E402

MODULE, TEETH = 2.0, 24

bore_and_key = [
    {"kind": "circle", "at": [0, 0], "d": "bore", "mode": "subtract"},
    {"kind": "rect", "at": [0, "bore/2"], "w": "key_w", "h": "2*key_t", "mode": "subtract"},
]
document = {
    "schema": 1,
    "units": "mm",
    "parameters": [
        {"name": "face_w", "value": 12, "label": "پهنای دنده"},
        {"name": "bore", "value": 12, "label": "قطر سوراخ محور"},
        {"name": "key_w", "value": 4, "label": "عرض جای خار"},
        {"name": "key_t", "value": 1.8, "label": "عمق جای خار در توپی"},
        {"name": "hub_d", "value": 28, "label": "قطر توپی"},
        {"name": "hub_h", "value": 9, "label": "برجستگی توپی"},
    ],
    "features": [
        {"id": "teeth_sk", "type": "sketch", "plane": "XY",
         "entities": [gears.outline(TEETH, MODULE), *bore_and_key]},
        {"id": "gear", "type": "extrude", "sketch": "teeth_sk", "distance": "face_w", "operation": "new"},
        {"id": "hub_sk", "type": "sketch", "plane": {"base": "XY", "offset": "face_w"},
         "entities": [{"kind": "circle", "at": [0, 0], "d": "hub_d"}, *bore_and_key]},
        {"id": "hub", "type": "extrude", "sketch": "hub_sk", "distance": "hub_h"},
        {"id": "hub_edge", "type": "chamfer",
         "edges": {"type": "circle", "d": "hub_d", "near": ["-hub_d/2", 0, "face_w + hub_h"]}, "distance": 1},
    ],
}
(HERE / "part.json").write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
