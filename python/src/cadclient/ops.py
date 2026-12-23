"""Builders for the operations of `Client.apply_changes`.

Any numeric value may be a number or an expression of parameters, e.g. "width/2".
"""
from __future__ import annotations

from typing import Any

Op = dict[str, Any]


def set_parameters(values: dict[str, float | str] | None = None, /, **named: float | str) -> Op:
    """set_parameters(width=80, half="width/2") or set_parameters({"name": value})."""
    merged = {**(values or {}), **named}
    return {"op": "set_parameters", "parameters": [{"name": k, "value": v} for k, v in merged.items()]}


def delete_parameters(*names: str) -> Op:
    return {"op": "delete_parameters", "names": list(names)}


def add_features(*features: dict[str, Any], after: str | None = None) -> Op:
    op: Op = {"op": "add_features", "features": list(features)}
    if after is not None:
        op["after"] = after
    return op


def update_feature(feature_id: str, /, **changes: Any) -> Op:
    """Replaces only the given fields; None removes a field."""
    return {"op": "update_feature", "id": feature_id, "changes": changes}


def delete_features(*ids: str) -> Op:
    return {"op": "delete_features", "ids": list(ids)}


def move_feature(feature_id: str, after: str | None) -> Op:
    """after=None moves the feature to the start."""
    return {"op": "move_feature", "id": feature_id, "after": after}


def set_document(doc: dict[str, Any]) -> Op:
    return {"op": "set_document", "doc": doc}
