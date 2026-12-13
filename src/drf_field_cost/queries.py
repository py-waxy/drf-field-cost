"""SQL recorded while a serializer field is on the stack."""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field


@dataclass
class FieldCost:
    """Cost of one serializer field path for a single profile run."""

    path: str
    sql: list[str] = field(default_factory=list)
    payload_bytes: int = 0
    inclusive_seconds: float = 0.0
    exclusive_seconds: float = 0.0

    @property
    def queries(self) -> int:
        return len(self.sql)


@dataclass
class _Frame:
    path: str
    child_elapsed: float = 0.0


_stack: ContextVar[tuple[_Frame, ...]] = ContextVar("drf_field_cost_stack", default=())


@dataclass
class QueryLog:
    """Queries seen during one profile, keyed by the innermost field."""

    fields: dict[str, FieldCost] = field(default_factory=dict)
    unattributed_sql: list[str] = field(default_factory=list)
    payload_bytes: int = 0
    structural_overhead: int = 0
    serialization_seconds: float = 0.0

    def touch(self, path: str) -> FieldCost:
        row = self.fields.get(path)
        if row is None:
            row = FieldCost(path)
            self.fields[path] = row
        return row

    def record(self, sql: str) -> None:
        stack = _stack.get()
        if stack:
            self.touch(stack[-1].path).sql.append(sql)
        else:
            self.unattributed_sql.append(sql)

    @property
    def unattributed_queries(self) -> int:
        return len(self.unattributed_sql)

    @property
    def query_total(self) -> int:
        attributed = sum(row.queries for row in self.fields.values())
        return self.unattributed_queries + attributed


def push(path: str):
    return _stack.set((*_stack.get(), _Frame(path)))


def finish(token, elapsed: float) -> float:
    """Close the active frame and return time spent in nested fields."""

    frame = _stack.get()[-1]
    child_elapsed = frame.child_elapsed
    _stack.reset(token)
    parent = _stack.get()
    if parent:
        parent[-1].child_elapsed += elapsed
    return child_elapsed


def wrapper(log: QueryLog):
    """Django ``execute_wrapper`` callback."""

    def wrap(execute, sql, params, many, context):
        log.record(sql)
        return execute(sql, params, many, context)

    return wrap
