"""Exclusive JSON sizes using Django REST Framework's renderer."""

from __future__ import annotations

from typing import Any

from rest_framework.renderers import JSONRenderer

from drf_field_cost.queries import QueryLog


def apply_payload(data: Any, log: QueryLog) -> None:
    """Record exclusive field sizes. They plus overhead equal the payload."""

    full = _nbytes(data)
    if isinstance(data, list):
        accounted = 0
        for item in data:
            accounted += _account_item(item, log)
    elif isinstance(data, dict):
        accounted = _account_item(data, log)
    else:
        accounted = 0
    log.payload_bytes = full
    log.structural_overhead = full - accounted


def _account_item(item: Any, log: QueryLog) -> int:
    if not isinstance(item, dict):
        return _nbytes(item)
    accounted = 0
    for key, value in item.items():
        accounted += _fill(value, key, log)
    return accounted


def _fill(value: Any, path: str, log: QueryLog) -> int:
    """Record the exclusive size of ``path``. Return the rendered size of ``value``."""

    rendered = _nbytes(value)
    if isinstance(value, dict):
        taken = 0
        for key, child in value.items():
            taken += _fill(child, f"{path}.{key}", log)
        exclusive = rendered - taken
    elif isinstance(value, list) and any(isinstance(item, dict) for item in value):
        taken = 0
        for item in value:
            if isinstance(item, dict):
                for key, child in item.items():
                    taken += _fill(child, f"{path}.{key}", log)
            else:
                taken += _nbytes(item)
        exclusive = rendered - taken
    else:
        exclusive = rendered
    log.touch(path).payload_bytes += exclusive
    return rendered


def _nbytes(value: Any) -> int:
    return len(JSONRenderer().render(value))
