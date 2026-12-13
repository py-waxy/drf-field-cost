# drf-field-cost

Know the cost of every serializer field.

`drf-field-cost` measures a Django REST Framework serializer and attributes the cost to each field: how long it took, how many queries it ran, and how much JSON it added. A slow list endpoint often comes from one field. The report names that field.

```text
GET /api/products/          100 products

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

inventory accounts for most of the serialization time and almost all of the queries.
description accounts for most of the payload.
```

It profiles the serializer you already have. It does not rewrite it, store results, or require a service.

## Install

```sh
pip install drf-field-cost
```

## Use

```python
from drf_field_cost import profile

with profile(ProductSerializer, products) as result:
    data = result.data

print(result.render())
result.to_json()
result.assert_budget(queries=10, serialization_ms=50)
```

`data` is the serializer output. The same call can render a text report or JSON, and the budget check is there for tests.

Field paths include nested serializers. A list (`many=True`) is aggregated across the objects in that run. `SerializerMethodField` is included.

## What is measured

| | |
| --- | --- |
| Time | Time spent resolving and representing the field, using a monotonic clock. Query time is included in that number, not added again. |
| Queries | Queries that run while that field is being evaluated. Each query is counted once. |
| Size | The field's contribution to the JSON payload, using a documented encoding. |

Queries that run before serialization, such as loading the queryset in the view, stay unattributed. They are reported separately so they are not blamed on a field.

Nested fields report inclusive time and exclusive time. Exclusive time is the field itself, without its children. Totals do not count the same query or the same bytes twice.

A field that takes about a millisecond is not a precise ranking. Instrumentation has overhead, and small times move between runs. A field that runs one query per row, or that dominates the payload, is the signal.

The package does not run the serializer an extra time, and it does not change the output or swallow exceptions.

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

## Status

The measurement rules above are the contract for the first release. The first release profiles a serializer you pass in, including model serializers, method fields, and nested lists, and it prints a text or JSON report you can assert on in tests.
