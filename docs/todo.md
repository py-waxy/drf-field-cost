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

## Task R1: License and package metadata

**Description:** Add an MIT license and fill package metadata so the distribution names the author, repository, and license.

**Acceptance criteria:**
- [x] `LICENSE` is the MIT text with copyright py-waxy
- [x] `pyproject.toml` has license, authors, repository URLs, and classifiers for Python 3.11+ and Django 4.2 / 5.2 / 6
- [x] README has a one-line License section and still installs from GitHub

**Verification:**
- [x] Manual check: metadata matches https://github.com/py-waxy/drf-field-cost

**Dependencies:** V1 complete

**Files likely touched:**
- `LICENSE`
- `pyproject.toml`
- `README.md`

**Estimated scope:** Small: 1-2 files

## Task R2: GitHub Actions

**Description:** Run the existing tests on three compatible Django/DRF pairs and run ruff.

**Acceptance criteria:**
- [x] `.github/workflows/ci.yml` has the three test pairs plus a ruff job
- [x] The floor pair (Django 4.2.*, DRF 3.15.*, Python 3.11) passes `pytest` locally

**Verification:**
- [x] Tests pass: `pytest` under Django 4.2.30 and DRF 3.15.2
- [x] Lint: `ruff check .` and `ruff format --check .`

**Dependencies:** Task R1

**Files likely touched:**
- `.github/workflows/ci.yml`

**Estimated scope:** Small: 1-2 files

## Task R3: Build the distributions

**Description:** Build an sdist and a wheel with hatchling and confirm they are clean for a later PyPI upload.

**Acceptance criteria:**
- [x] `dist/` contains one sdist and one wheel
- [x] `twine check` passes
- [x] The wheel contains `drf_field_cost` and does not contain `tests` or `docs`
- [x] `dist/` stays gitignored

**Verification:**
- [x] Manual check: `python -m build` and `twine check dist/*`

**Dependencies:** Task R1

**Files likely touched:**
- none permanently (artifacts in `dist/`)

**Estimated scope:** Small: 1-2 files

## Task R4: Record the release phase

**Description:** Append the release work to the plan and todo without changing V1 history or the deferred-feature checkpoint.

**Acceptance criteria:**
- [x] `docs/plan.md` and `docs/todo.md` include the release tasks
- [x] The V1 deferred-work review checkbox stays unchecked

**Verification:**
- [x] Manual check: V1 checkboxes unchanged except for the new release section

**Dependencies:** Tasks R1–R3

**Files likely touched:**
- `docs/plan.md`
- `docs/todo.md`

**Estimated scope:** Small: 1-2 files

## Checkpoint: Release-ready

- [x] `pytest` and ruff pass on the current local environment
- [x] Floor pair tested locally
- [x] README still installs from GitHub
- [x] Nothing was uploaded to PyPI

## Task I1: FieldStat and sealed fields

**Description:** Add frozen `FieldStat` and return copies from `ProfileResult.fields`. Keep `FieldCost` private. Fix `_stack` typing.

**Acceptance criteria:**
- [x] `result.fields[path]` has no `.sql` / `.inclusive_seconds`
- [x] Mutating a returned row cannot change a later read

**Verification:**
- [x] Tests pass: `pytest tests/test_public_surface.py tests/test_timing.py`

**Dependencies:** Release-ready complete

**Files likely touched:**
- `src/drf_field_cost/profile.py`
- `src/drf_field_cost/queries.py`

**Estimated scope:** Small: 1-2 files

## Task I2: Exports, py.typed, mypy CI

**Description:** Export the real public types and type-check the package.

**Acceptance criteria:**
- [x] `__all__` is `FieldStat`, `ProfileResult`, `profile`
- [x] `py.typed` is present
- [x] CI runs `mypy src/drf_field_cost --ignore-missing-imports`

**Verification:**
- [x] `mypy src/drf_field_cost --ignore-missing-imports`

**Dependencies:** Task I1

**Files likely touched:**
- `src/drf_field_cost/__init__.py`
- `src/drf_field_cost/py.typed`
- `pyproject.toml`
- `.github/workflows/ci.yml`

**Estimated scope:** Small: 1-2 files

## Task I3: Public-interface tests

**Description:** Point timing tests at milliseconds and add surface tests that stay on `profile` only.

**Acceptance criteria:**
- [x] Timing asserts use `inclusive_ms` / `exclusive_ms`
- [x] `tests/test_public_surface.py` covers exports, frozen rows, and no `sql`
- [x] No test imports `QueryLog`, `FieldCost`, `payload`, or `report`

**Verification:**
- [x] Tests pass: `pytest`

**Dependencies:** Task I1

**Files likely touched:**
- `tests/test_timing.py`
- `tests/test_public_surface.py`

**Estimated scope:** Small: 1-2 files

## Task I4: Package docs

**Description:** Add CHANGELOG, CONTRIBUTING, and SECURITY. Note public types in the README.

**Acceptance criteria:**
- [x] Those three files exist
- [x] README still installs from GitHub and names `ProfileResult` / `FieldStat`

**Verification:**
- [x] Manual check: links resolve in-repo

**Dependencies:** Task I2

**Files likely touched:**
- `CHANGELOG.md`
- `CONTRIBUTING.md`
- `SECURITY.md`
- `README.md`

**Estimated scope:** Small: 1-2 files

## Task I5: Record the interface lock

**Description:** Append this phase and the deferred deepenings without changing V1 history.

**Acceptance criteria:**
- [x] `docs/plan.md` and `docs/todo.md` include the interface-lock tasks
- [x] Deferred deepenings are listed as out of scope
- [x] The V1 deferred-work review checkbox stays unchecked

**Verification:**
- [x] Manual check: V1 checkboxes unchanged except for the new section

**Dependencies:** Tasks I1–I4

**Files likely touched:**
- `docs/plan.md`
- `docs/todo.md`

**Estimated scope:** Small: 1-2 files

## Checkpoint: Interface locked

- [x] `pytest`, ruff, and mypy pass
- [x] Public interface is `profile` + `ProfileResult` + `FieldStat`
- [x] No PyPI upload
