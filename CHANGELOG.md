# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-13

### Added

- `profile(serializer_class, data, *, many=False, context=None)` context manager that serializes once and attributes time, SQL queries, and exclusive JSON size to each field path.
- Public types `ProfileResult` and frozen `FieldStat` (`path`, `queries`, `payload_bytes`, `inclusive_ms`, `exclusive_ms`).
- `render()` and `to_json()` reports, plus `assert_budget` / `assert_field_budget` for tests.
- MIT license, package metadata, and CI across Django 4.2, 5.2, and 6.
