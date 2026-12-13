"""Text and JSON reports for one profile run."""

from __future__ import annotations

import json

from drf_field_cost.queries import FieldCost, QueryLog


def render(log: QueryLog) -> str:
    lines = [
        f"Serialization  {_ms(log.serialization_seconds):.0f} ms",
        f"SQL queries    {log.query_total}",
        f"JSON size      {log.payload_bytes} B",
        "",
        f"{'Field':<24} {'Time':>8} {'Queries':>8} {'Size':>8}",
    ]
    for row in log.fields.values():
        time_ms = f"{_ms(row.inclusive_seconds):.0f} ms"
        size = f"{row.payload_bytes} B"
        lines.append(f"{row.path:<24} {time_ms:>8} {row.queries:>8} {size:>8}")
    query_leader = _leader(log, key=lambda row: row.queries)
    size_leader = _leader(log, key=lambda row: row.payload_bytes)
    if query_leader is not None:
        lines.append(f"{query_leader.path} accounts for the most queries.")
    if size_leader is not None:
        lines.append(f"{size_leader.path} accounts for the most payload.")
    return "\n".join(lines)


def to_json(log: QueryLog) -> str:
    payload = {
        "serialization_ms": _ms(log.serialization_seconds),
        "query_total": log.query_total,
        "unattributed_queries": log.unattributed_queries,
        "payload_bytes": log.payload_bytes,
        "structural_overhead": log.structural_overhead,
        "fields": [
            {
                "path": row.path,
                "queries": row.queries,
                "inclusive_ms": _ms(row.inclusive_seconds),
                "exclusive_ms": _ms(row.exclusive_seconds),
                "payload_bytes": row.payload_bytes,
            }
            for row in log.fields.values()
        ],
    }
    return json.dumps(payload)


def _leader(log: QueryLog, *, key) -> FieldCost | None:
    rows = [row for row in log.fields.values() if key(row)]
    if not rows:
        return None
    return max(rows, key=key)


def _ms(seconds: float) -> float:
    return seconds * 1000
