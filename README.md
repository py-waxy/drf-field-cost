# drf-field-cost

Know the cost of every serializer field.

`drf-field-cost` profiles a Django REST Framework serializer and attributes that one run to each field: time, SQL queries, and JSON size. A slow list endpoint often comes from one field. The report names the field that ran the most queries and the field that added the most bytes.

An illustration of a 100-product list:

```text
Serialization               184 ms
SQL queries                 105
JSON size                   128 KB

Field            Time     Queries    Size
inventory        130 ms   100        32 KB
images            20 ms     0        10 KB
category          12 ms     5         4 KB
description        4 ms     0        75 KB
price              3 ms     0         2 KB
name               2 ms     0         4 KB
id                 1 ms     0         1 KB

inventory accounts for the most queries.
description accounts for the most payload.
```

`render()` prints this kind of report, with sizes in bytes.

The call profiles the serializer you already have. It does not rewrite it, store results, or add a service.

## Install

Python 3.11 or newer, Django 4.2 or newer, and Django REST Framework 3.15 or newer.

```sh
pip install git+https://github.com/py-waxy/drf-field-cost.git
```

## Use

```python
from drf_field_cost import profile

with profile(ProductSerializer, products, many=True) as result:
    data = result.data

print(result.render())
result.to_json()
result.assert_budget(queries=10, serialization_ms=50)
```

`data` is the serializer output from that same call. `render()` is the text report. `to_json()` returns the same measurements as a JSON string. The budget check is for tests.

The public types are `ProfileResult` and frozen `FieldStat` rows on `result.fields`. See [CHANGELOG.md](CHANGELOG.md).

Pass `many=False` for one object. Pass `context` when the serializer expects it. Field paths are dotted, such as `category.name`. A list is one report for the whole run. `SerializerMethodField` is included.

## What is measured

| Measurement | What it counts |
| --- | --- |
| Time | Time spent resolving and representing the field, using a monotonic clock. Query time is included in that number, not added again. |
| Queries | Queries that run while that field is being evaluated. Each query is counted once, on the innermost field. |
| Size | The field's exclusive contribution to the JSON payload, using Django REST Framework's `JSONRenderer`. |

Queries that finish before `profile()` starts are outside the run. Queries that run inside the `with` block before any field is active, such as evaluating the queryset, are unattributed so they are not blamed on a field.

Nested fields have inclusive time and exclusive time. Exclusive time is the field itself, without its children. Exclusive field sizes plus structural overhead equal the full payload.

A field that takes about a millisecond is not a precise ranking. Instrumentation has overhead, and small times move between runs. A field that runs one query per row, or that dominates the payload, is the signal.

The package serializes once. It does not change the output, and an exception in a field still propagates.

## Budgets

Budgets are whatever you set. A test fails when a profiled run exceeds them. There is no default limit.

```python
result.assert_budget(
    queries=10,
    serialization_ms=50,
    payload_bytes=100_000,
)
```

A field budget is the same idea, aimed at one path:

```python
result.assert_field_budget("inventory", queries=1)
```

## What this is not

`drf-field-cost` attributes serializer cost. Django's `assertNumQueries`, django-perf-rec, Django Debug Toolbar, and Django Silk already cover request-level queries and debugging. Use those for the request. Use this when you need the field.

It is not a production monitor, a dashboard, a load tester, or an optimizer that rewrites queries for you.

## License

MIT. See [LICENSE](LICENSE).
