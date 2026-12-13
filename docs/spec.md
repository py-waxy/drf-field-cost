# Spec: drf-field-cost — V1

The public contract is [README.md](../README.md). This spec says how V1 meets it.

## Objective

A Django REST Framework developer can profile a serializer they already have and see which field took the time, which field ran the queries, and which field added the bytes.

The user is someone maintaining a DRF API. Success is a report they can check by hand on a fixture where one field is known to be expensive, plus a budget assertion they can put in a test.

V1 does not replace `assertNumQueries`, django-perf-rec, Django Debug Toolbar, or Django Silk. Those measure the request. This attributes cost to serializer fields.

## Tech Stack

- Python 3.11+
- Django 4.2+
- Django REST Framework 3.15+
- pytest and pytest-django for the package tests
- No runtime dependencies beyond Django and Django REST Framework

## Commands

```sh
# Install the project and test dependencies
pip install -e ".[dev]"

# Tests
pytest

# Lint
ruff check .
ruff format --check .
```

There is no dev server. The package is a library.

## Project Structure

```text
src/drf_field_cost/     Package: profile(), report rendering, budgets
tests/                  Pytest cases, including a small Django project fixture
docs/                   Spec, plan, and task list
README.md               Public contract
```

The import path is `drf_field_cost`. The distribution name is `drf-field-cost`.

## Code Style

Public usage matches the README:

```python
from drf_field_cost import profile

with profile(ProductSerializer, products) as result:
    data = result.data

result.render()  # text
result.to_json()  # str
result.assert_budget(queries=10, serialization_ms=50, payload_bytes=100_000)
result.assert_field_budget("inventory", queries=1)
```

- `products` may be one instance or a list/queryset. A list is aggregated into one report.
- `result.data` is the value `ProductSerializer(products, many=...).data` would have returned.
- Field paths use dotted names. Nested fields look like `category.name`. A method field uses its serializer field name.
- Measurements are plain data on the result: one row per field path, plus an unattributed bucket.
- Ruff formats the package. Names are verbs for functions and nouns for results.

## Testing Strategy

pytest. Tests live in `tests/`. They use Django’s test database and real DRF serializers, not mocks of `to_representation`.

Required cases:

- A `SerializerMethodField` that runs one query per object is attributed to that field, once per object, with no second serialization pass.
- A nested serializer’s queries are attributed to the nested path, and the parent total does not count those queries again.
- A queryset evaluated before `profile()` is unattributed, not charged to the first field.
- JSON size of a large text field is larger than the size of a short field, using the documented encoding, and the field sizes plus structural overhead equal the full payload size.
- `result.data` equals a normal serializer call on the same input.
- An exception inside a field still propagates, and no partial success is reported as a finished profile.
- `assert_budget` and `assert_field_budget` fail when the number is over the limit and pass when it is within the limit.
- Inclusive and exclusive time are both present for a nested field. Exclusive time does not include children.

Coverage target: the attribution and budget modules are fully covered by these cases. A benchmark script is not required for V1.

## Boundaries

- Always: Profile only when the caller enters `profile()`. Preserve serializer output and exceptions. Count each query once. Keep unattributed queries out of field rows. Document the JSON encoding next to the size code.
- Ask first: Adding a runtime dependency, supporting a DRF or Django version outside the stack above, or changing the `profile()` signature in the README.
- Never: Add a dashboard, database storage, network calls, or a background worker. Rewrite serializers or inject `INSTALLED_APPS`. Present a roughly 1 ms field time as a precise ranking. Run the serializer twice to measure it. Hide an exception raised during serialization.

## Success Criteria

- [ ] `profile(Serializer, instance_or_list)` yields `data` equal to an unprofiled serialization of the same input.
- [ ] A method field that queries once per row is the field with that query count. The count equals the number of rows.
- [ ] Queries from a child field appear on the child path and are not added again on the parent.
- [ ] Queries that run during `profile()` before any field is active appear only in the unattributed bucket. Queries that finished before `profile()` starts are outside the run.
- [ ] Each field row has an exclusive JSON byte size. The sum of field sizes and documented structural overhead equals the encoded output size.
- [ ] Each field row has inclusive and exclusive monotonic timing. Query duration is inside the field time, not a second total.
- [ ] `render()` names the field with the most queries and the field with the most bytes when one field leads each.
- [ ] `to_json()` contains the same field rows, the unattributed bucket, and the totals.
- [ ] `assert_budget` and `assert_field_budget` raise `AssertionError` over the limit and return normally at the limit.
- [ ] A field that raises still raises, and `data` is not returned as if profiling succeeded.

## Out of Scope (Deferred)

- CLI (`drf-field-cost` command) — the README workflow is the Python API.
- Pytest plugin and fixtures — tests call `assert_budget` directly.
- Request middleware and view timing — V1 profiles a serializer the caller passes in.
- Pull-request diffs, baselines, and dataset-scaling sweeps — need a trusted single-run report first.
- Charts and percentage graphics — text and JSON are enough.
- Automatic `select_related` or `prefetch_related` — this reports cost, it does not rewrite queries.
- Production collection, storage, and dashboards — local, opt-in, one call.

## Open Questions

- Are Python 3.11, Django 4.2, and DRF 3.15 the right floors?
- Should `profile()` accept an already-constructed serializer instance as well as `(serializer_class, data)`?
