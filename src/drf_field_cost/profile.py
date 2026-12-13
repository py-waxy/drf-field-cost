"""Opt-in profiling for one Django REST Framework serialization."""

from __future__ import annotations

import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

from django.db import connection
from rest_framework import serializers

from drf_field_cost.payload import apply_payload
from drf_field_cost.queries import FieldCost, QueryLog, finish, push, wrapper
from drf_field_cost.report import render
from drf_field_cost.report import to_json as dump_json


@dataclass(frozen=True)
class FieldStat:
    """Public cost of one serializer field path for a single profile run."""

    path: str
    queries: int
    payload_bytes: int
    inclusive_ms: float
    exclusive_ms: float


def _field_stat(row: FieldCost) -> FieldStat:
    return FieldStat(
        path=row.path,
        queries=row.queries,
        payload_bytes=row.payload_bytes,
        inclusive_ms=row.inclusive_seconds * 1000,
        exclusive_ms=row.exclusive_seconds * 1000,
    )


class ProfileResult:
    """Serializer output plus exclusive query counts for this run."""

    def __init__(
        self,
        serializer_class: type[serializers.BaseSerializer],
        data: Any,
        *,
        many: bool,
        context: dict[str, Any] | None,
        log: QueryLog,
    ) -> None:
        self._serializer_class = serializer_class
        self._input = data
        self._many = many
        self._context = context
        self._log = log
        self._value: Any = None
        self._executed = False

    @property
    def data(self) -> Any:
        self._execute()
        return self._value

    @property
    def fields(self) -> dict[str, FieldStat]:
        self._execute()
        return {path: _field_stat(row) for path, row in self._log.fields.items()}

    @property
    def unattributed_queries(self) -> int:
        self._execute()
        return self._log.unattributed_queries

    @property
    def query_total(self) -> int:
        self._execute()
        return self._log.query_total

    @property
    def payload_bytes(self) -> int:
        self._execute()
        return self._log.payload_bytes

    @property
    def structural_overhead(self) -> int:
        self._execute()
        return self._log.structural_overhead

    @property
    def serialization_ms(self) -> float:
        self._execute()
        return self._log.serialization_seconds * 1000

    def render(self) -> str:
        self._execute()
        return render(self._log)

    def to_json(self) -> str:
        self._execute()
        return dump_json(self._log)

    def assert_budget(
        self,
        *,
        queries: int | None = None,
        serialization_ms: float | None = None,
        payload_bytes: int | None = None,
    ) -> None:
        self._execute()
        if queries is not None and self.query_total > queries:
            raise AssertionError(f"queries {self.query_total} over budget {queries}")
        if serialization_ms is not None and self.serialization_ms > serialization_ms:
            message = (
                f"serialization {self.serialization_ms:.1f} ms "
                f"over budget {serialization_ms}"
            )
            raise AssertionError(message)
        if payload_bytes is not None and self.payload_bytes > payload_bytes:
            raise AssertionError(
                f"payload {self.payload_bytes} B over budget {payload_bytes}"
            )

    def assert_field_budget(self, path: str, *, queries: int | None = None) -> None:
        self._execute()
        row = self.fields[path]
        if queries is not None and row.queries > queries:
            raise AssertionError(f"{path} queries {row.queries} over budget {queries}")

    def _execute(self) -> None:
        if self._executed:
            return
        serializer = self._serializer_class(
            self._input,
            many=self._many,
            context=self._context,
        )
        _instrument(serializer, self._log)
        started = time.perf_counter()
        self._value = serializer.data
        self._log.serialization_seconds = time.perf_counter() - started
        apply_payload(self._value, self._log)
        self._executed = True


@contextmanager
def profile(
    serializer_class: type[serializers.BaseSerializer],
    data: Any,
    *,
    many: bool = False,
    context: dict[str, Any] | None = None,
) -> Iterator[ProfileResult]:
    """Serialize ``data`` once and record which field ran each query.

    Queries that run inside the ``with`` block before a field is active, including
    fetching a queryset at the start of a list, are left unattributed.
    """

    log = QueryLog()
    result = ProfileResult(
        serializer_class,
        data,
        many=many,
        context=context,
        log=log,
    )
    with connection.execute_wrapper(wrapper(log)):
        yield result
        result._execute()


def _instrument(serializer: serializers.BaseSerializer, log: QueryLog) -> None:
    if isinstance(serializer, serializers.ListSerializer):
        _instrument_fields(serializer.child, "", log)
        return
    _instrument_fields(serializer, "", log)


def _instrument_fields(
    serializer: serializers.BaseSerializer,
    parent: str,
    log: QueryLog,
) -> None:
    for name, field in serializer.fields.items():
        path = f"{parent}.{name}" if parent else name
        _wrap(field, path, log)


def _wrap(field: serializers.Field, path: str, log: QueryLog) -> None:
    log.touch(path)
    _wrap_method(field, "get_attribute", path, log)
    _wrap_method(field, "to_representation", path, log)
    if isinstance(field, serializers.ListSerializer):
        _instrument_fields(field.child, path, log)
    elif isinstance(field, serializers.BaseSerializer):
        _instrument_fields(field, path, log)


def _wrap_method(field: serializers.Field, name: str, path: str, log: QueryLog) -> None:
    original = getattr(field, name)

    def wrapped(*args, **kwargs):
        token = push(path)
        started = time.perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            elapsed = time.perf_counter() - started
            child_elapsed = finish(token, elapsed)
            row = log.touch(path)
            row.inclusive_seconds += elapsed
            row.exclusive_seconds += elapsed - child_elapsed

    setattr(field, name, wrapped)
