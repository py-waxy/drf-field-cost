# Tasks: drf-field-cost V1

Source: [plan.md](plan.md) and [spec.md](spec.md)

Definition of done for every task: acceptance criteria below, tests that fail without the change and pass with it, `pytest` green, `ruff check .` and `ruff format --check .` clean, no extra public API beyond that task.

## Task 1: Package skeleton and profile() output equality

**Description:** Create the installable package and a `profile()` context manager that serializes once and returns data identical to a normal DRF serializer call. The result exists, with empty field rows, so later tasks can fill it.

**Acceptance criteria:**
- [x] `pip install -e ".[dev]"` works and `import drf_field_cost` succeeds
- [x] `profile(Serializer, instance).data` equals `Serializer(instance).data` for a model serializer and for `many=True`
- [x] An exception raised in a field propagates out of `profile()`

**Verification:**
- [x] Tests pass: `pytest tests/test_profile_output.py`
- [x] Build succeeds: `pip install -e ".[dev]"`
- [x] Manual check: no `INSTALLED_APPS` entry is required

**Dependencies:** None

**Files likely touched:**
- `pyproject.toml`
- `src/drf_field_cost/__init__.py`
- `src/drf_field_cost/profile.py`
- `tests/conftest.py`
- `tests/test_profile_output.py`

**Estimated scope:** Medium: 3-5 files

## Task 2: Attribute queries to a method field

**Description:** While a field’s `get_attribute` or `to_representation` runs, count SQL on that field. A `SerializerMethodField` that queries once per row owns that count.

**Acceptance criteria:**
- [x] A method field over N objects reports N queries on that field name
- [x] Each query is stored once
- [x] The serializer still runs only once

**Verification:**
- [x] Tests pass: `pytest tests/test_query_attribution.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: the test queryset starts empty of extra queries before `profile()`

**Dependencies:** Task 1

**Files likely touched:**
- `src/drf_field_cost/profile.py`
- `src/drf_field_cost/queries.py`
- `tests/test_query_attribution.py`

**Estimated scope:** Medium: 3-5 files

## Task 3: Nested queries, unattributed queries, no double-counting

**Description:** Child-field queries stay on the child path. Queries that ran before `profile()` stay unattributed. The report total equals the number of queries observed, not the sum of inclusive parent counts.

**Acceptance criteria:**
- [x] A nested field’s queries appear on the dotted path and are not also added to the parent’s exclusive count
- [x] A query inside `profile()` before any field is active is unattributed. A query that finished before `profile()` starts is outside this run.
- [x] The aggregate query total counts each query once

**Verification:**
- [x] Tests pass: `pytest tests/test_query_attribution.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: parent exclusive count is zero when only the child queried

**Dependencies:** Task 2

**Files likely touched:**
- `src/drf_field_cost/profile.py`
- `src/drf_field_cost/queries.py`
- `tests/test_query_attribution.py`

**Estimated scope:** Small: 1-2 files

## Checkpoint: After Tasks 1-3

- [x] `pytest` passes
- [x] Output equality, method-field queries, nested exclusivity, and unattributed queries are all covered
- [x] Review with human before size and time

## Task 4: Exclusive JSON size that sums to the payload

**Description:** Measure each field’s exclusive contribution with `JSONRenderer`, including nested objects, so exclusive sizes add up to the rendered payload.

**Acceptance criteria:**
- [x] A long text field’s exclusive size is larger than a short field’s
- [x] Sum of exclusive field sizes equals `len(JSONRenderer().render(result.data))`
- [x] Nested children are not included again in the parent’s exclusive size

**Verification:**
- [x] Tests pass: `pytest tests/test_payload.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: a decimal or datetime field uses DRF’s renderer, not a hand-rolled encoder

**Dependencies:** Task 1

**Files likely touched:**
- `src/drf_field_cost/payload.py`
- `src/drf_field_cost/profile.py`
- `tests/test_payload.py`

**Estimated scope:** Medium: 3-5 files

## Task 5: Inclusive and exclusive time

**Description:** Record monotonic time around each field. Exclusive time subtracts children. Query time is not added as a second number.

**Acceptance criteria:**
- [x] Every field row has inclusive and exclusive durations
- [x] A parent’s exclusive time is less than its inclusive time when a child does measurable work
- [x] The row does not expose query duration as an extra cost on top of field time

**Verification:**
- [x] Tests pass: `pytest tests/test_timing.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: a slow method field’s inclusive time is greater than a no-op field’s

**Dependencies:** Task 3

**Files likely touched:**
- `src/drf_field_cost/profile.py`
- `tests/test_timing.py`

**Estimated scope:** Small: 1-2 files

## Checkpoint: After Tasks 4-5

- [x] `pytest` passes
- [x] A field row can show queries, exclusive bytes, and both times together
- [x] Review with human before reports and budgets

## Task 6: Text and JSON reports

**Description:** `render()` prints totals and field rows, and names the field that led queries and the field that led bytes. `to_json()` carries the same rows, the unattributed bucket, and the totals.

**Acceptance criteria:**
- [x] When one field has the most queries and another has the most bytes, `render()` names both
- [x] `to_json()` parses to those rows and the unattributed bucket
- [x] Time order is not described as exact when gaps are about a millisecond

**Verification:**
- [x] Tests pass: `pytest tests/test_report.py`
- [x] Build succeeds: `pytest`
- [x] Manual check: the text report’s column meanings match the README

**Dependencies:** Tasks 4 and 5

**Files likely touched:**
- `src/drf_field_cost/report.py`
- `src/drf_field_cost/profile.py`
- `tests/test_report.py`

**Estimated scope:** Medium: 3-5 files

## Task 7: Budget assertions and raised field errors

**Description:** `assert_budget` and `assert_field_budget` enforce caller-supplied limits. A field that raises still raises, and no successful `data` is produced.

**Acceptance criteria:**
- [x] `assert_budget(queries=..., serialization_ms=..., payload_bytes=...)` passes at the limit and raises `AssertionError` over it
- [x] `assert_field_budget("inventory", queries=1)` passes at 1 and fails above 1
- [x] A raising field propagates, and the context does not yield a successful result

**Verification:**
- [x] Tests pass: `pytest tests/test_budgets.py tests/test_profile_output.py`
- [x] Build succeeds: `pytest` and `ruff check .`
- [x] Manual check: README signatures match the methods

**Dependencies:** Task 6

**Files likely touched:**
- `src/drf_field_cost/profile.py`
- `tests/test_budgets.py`
- `README.md`

**Estimated scope:** Small: 1-2 files

## Checkpoint: V1 complete

- [x] Every success criterion in `spec.md` has a test
- [x] `pytest` and `ruff check .` pass
- [x] README `profile()`, `render()`, and budget examples match the code
- [ ] Review with human before any deferred work (CLI, middleware, baselines)
