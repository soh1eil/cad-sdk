"""Involute gear outlines as `path` sketch entities (standard library only).

Each flank is one three-point arc through the involute, which is close enough for
display, printing a test fit and layout work. It is not a manufacturing-grade profile.
"""
from __future__ import annotations

import math

PRESSURE_ANGLE = math.radians(20)


def _involute(angle: float) -> float:
    return math.tan(angle) - angle


def outline(teeth: int, module: float, *, phase: float = 0.0, at: tuple[float, float] = (0.0, 0.0),
            backlash: float = 0.15, addendum: float = 1.0, dedendum: float = 1.25) -> dict:
    """The outline of an external gear: tooth 0 is centred at `phase` degrees.

    For the hole of an internal (ring) gear, swap addendum and dedendum and pass a
    negative backlash: the outline is then the shape to cut out of a disc.
    """
    pitch_r = module * teeth / 2
    base_r = pitch_r * math.cos(PRESSURE_ANGLE)
    tip_r = pitch_r + addendum * module
    root_r = pitch_r - dedendum * module
    start_r = max(root_r, base_r)
    half = math.pi / (2 * teeth) - backlash / (2 * pitch_r)  # half tooth angle at the pitch circle

    def half_angle(r: float) -> float:
        return half + _involute(PRESSURE_ANGLE) - _involute(math.acos(min(1.0, base_r / r)))

    def point(r: float, angle: float) -> list[float]:
        return [round(at[0] + r * math.cos(angle), 4), round(at[1] + r * math.sin(angle), 4)]

    pitch = 2 * math.pi / teeth
    mid_r = (start_r + tip_r) / 2
    segments: list[dict] = []
    start = None
    for k in range(teeth):
        centre = math.radians(phase) + k * pitch
        root_left = point(root_r, centre - half_angle(start_r))
        if start is None:
            start = root_left
        else:  # the root arc from the previous tooth
            segments.append({"to": root_left, "via": point(root_r, centre - pitch / 2)})
        if start_r > root_r:  # below the base circle the flank is a straight radial line
            segments.append({"to": point(start_r, centre - half_angle(start_r))})
        segments.append({"to": point(tip_r, centre - half_angle(tip_r)),
                         "via": point(mid_r, centre - half_angle(mid_r))})
        segments.append({"to": point(tip_r, centre + half_angle(tip_r)), "via": point(tip_r, centre)})
        segments.append({"to": point(start_r, centre + half_angle(start_r)),
                         "via": point(mid_r, centre + half_angle(mid_r))})
        if start_r > root_r:
            segments.append({"to": point(root_r, centre + half_angle(start_r))})
    # Last root arc, back to the first point.
    segments.append({"to": start, "via": point(root_r, math.radians(phase) - pitch / 2)})
    return {"kind": "path", "start": start, "segments": segments, "closed": True}
