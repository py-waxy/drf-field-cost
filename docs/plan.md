# Implementation Plan: drf-field-cost V1

Source spec: [spec.md](spec.md)

## Overview

Build a library whose only public entry is `profile(serializer_class, data)`. Entering it serializes once. The result carries the serializer output plus one row per field path: exclusive queries, exclusive JSON bytes, and inclusive and exclusive time. Queries that ran before serialization stay in an unattributed bucket. Budgets assert on those numbers. Text and JSON reports print the same rows.

## Architecture Decisions

- **Call shape.** `profile(serializer_class, data, *, many=False, context=None)`. An already-built serializer instance is out of V1. The README example is the API.
- **One pass.** `result.data` constructs the serializer and reads `.data` once. Measurement wraps fields on that instance. It does not call `is_valid()` or serialize again.
- **Active field.** A `contextvars.ContextVar` stack names the field currently inside `get_attribute` or `to_representation`. The innermost name owns the work. Nested paths are dotted (`category.name`).
- **Queries.** `connection.execute_wrapper` records each SQL string while a field is active. No active field means unattributed. A query is stored once, on the innermost field. A parent’s inclusive query count is its own queries plus its children’s, and reports that sum as inclusive so the exclusive column is what the README table shows. Aggregate query total counts each query once.
- **JSON size.** Bytes are `len(JSONRenderer().render(value))`, the same encoder DRF uses for a response. Leaf exclusive size is that rendering. Nested exclusive size is the parent’s rendered size minus its children’s exclusive sizes, so braces and keys are not assigned to a child and are not counted twice. Sum of exclusive sizes equals the full rendered payload.
- **Time.** `time.perf_counter` around the field’s attribute fetch and `to_representation`. Exclusive time subtracts children. Query time stays inside the field time. Rows near 1 ms are printed, and the report does not rank them as a precise order.
- **Versions.** Python 3.11+, Django 4.2+, DRF 3.15+, as in the spec. Tests run on SQLite through pytest-django.
- **Packaging.** `src/drf_field_cost`, setuptools or hatchling, no `INSTALLED_APPS`, no runtime dependencies beyond Django and DRF.

## Task List

Full acceptance criteria, verification, and file lists are in [todo.md](todo.md).

### Phase 1: A profile that returns real data

- [x] Task 1: Package skeleton and `profile()` output equality
- [x] Task 2: Attribute queries to a method field
- [x] Task 3: Nested queries, unattributed queries, no double-counting

### Checkpoint: Attribution

- [x] The three query cases in the spec pass
- [x] `result.data` still matches an unprofiled serializer

### Phase 2: Size and time

- [x] Task 4: Exclusive JSON size that sums to the payload
- [x] Task 5: Inclusive and exclusive time

### Checkpoint: Full rows

- [x] A field row has queries, bytes, and both times
- [x] Pytest is green

### Phase 3: Reports and budgets

- [x] Task 6: Text and JSON reports
- [x] Task 7: Budget assertions and raised field errors

### Checkpoint: V1 contract

- [x] Every success criterion in `spec.md` is covered by a test
- [x] `ruff check .` and `pytest` pass
- [x] README examples match the implemented signatures

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| DRF runs queries in `get_attribute` before `to_representation` | High | Time and query scope wrap both methods |
| `many=True` uses a `ListSerializer` whose child is a different instance | High | Bind wrappers on the child that actually runs, and aggregate rows across items |
| Stdlib `json.dumps` disagrees with DRF’s renderer on decimals and datetimes | Medium | Size uses `JSONRenderer` |
| Nested size math double-counts or goes negative | High | Task 4’s fixture has a known payload and asserts the sum |
| Instrumentation overhead swamps 1 ms fields | Medium | Do not sort a “winner” by time unless the gap is large; queries and bytes are the ranking the report states |

## Open Questions

None for V1. The version floors in the spec stand. An already-constructed serializer stays deferred.

## Parallelization

Tasks 1 through 7 are sequential. Each one changes the same result object. Do not split them across sessions that edit `profile` at the same time.

## Phase: Release-ready package

No new profiling features. Make the public repo installable: MIT license, PyPI metadata, GitHub Actions across the documented Django floor and current Django, and a verified sdist/wheel. Do not upload to PyPI. The README install line stays the GitHub URL.

### Decisions

- License is MIT, copyright py-waxy.
- Metadata author is `py-waxy <py.waxy@gmail.com>`.
- CI pairs: Python 3.11 / Django 4.2 / DRF 3.15; Python 3.12 / Django 5.2 / DRF 3.16; Python 3.13 / Django 6 / DRF >= 3.17. One ruff job.

### Task List

- [x] Task R1: License and package metadata
- [x] Task R2: GitHub Actions
- [x] Task R3: Build the distributions
- [x] Task R4: Record this phase in docs

### Checkpoint: Release-ready

- [x] `pytest` and ruff pass on the current local environment
- [x] The floor Django/DRF pair was tested locally (Django 4.2.30, DRF 3.15.2, Python 3.11)
- [x] README still installs from GitHub
- [x] Nothing was uploaded to PyPI

## Phase: Rollout interface lock

Freeze the caller-facing contract the architecture review flagged. Do not collapse `QueryLog` into a single run type, do not name a SQL adapter, and do not colocate the stack with field wrapping. Do not upload to PyPI.

### Decisions

- Public field row is frozen `FieldStat` with milliseconds.
- `ProfileResult.fields` returns a new dict of `FieldStat`; `FieldCost` stays private.
- Exports are `profile`, `ProfileResult`, `FieldStat`, plus `py.typed`.
- Package docs: CHANGELOG, CONTRIBUTING, SECURITY.

### Deferred deepenings

- One run type that owns store + report input
- Named Django SQL adapter
- Colocate stack with field wrapping

### Task List

- [x] Task I1: `FieldStat` and sealed `fields`
- [x] Task I2: Exports, `py.typed`, mypy in CI
- [x] Task I3: Public-interface tests
- [x] Task I4: Package docs
- [x] Task I5: Record this phase

### Checkpoint: Interface locked

- [x] `pytest`, ruff, and mypy on `src/drf_field_cost` pass
- [x] Public interface is `profile` + `ProfileResult` + `FieldStat`
- [x] No PyPI upload
