# Contributing

## Setup

Python 3.11 or newer.

```sh
pip install -e ".[dev]"
```

## Checks

```sh
pytest
ruff check .
ruff format --check .
mypy src/drf_field_cost --ignore-missing-imports
```

Tests use Django’s SQLite test database through pytest-django. There is no manage.py or migration step for the package tests.

## Scope

The public interface is `profile`, `ProfileResult`, and `FieldStat`. Keep `QueryLog` and `FieldCost` private. Do not add a dashboard, CLI, middleware, or query rewriter without an explicit request.
