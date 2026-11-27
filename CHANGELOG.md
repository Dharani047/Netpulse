# Changelog

## Unreleased

- Added device summaries, simulated async probes, offline API documentation, and structured request tracing.
- Added request-scoped database transactions and a selectable SQLite backend while preserving the existing Alembic revisions.

## v0.2.0

- Built a FastAPI device monitoring API with validation, status updates, health checks, and offline alerts.
- Organized device operations into routes, services, and repositories, with an in-memory backend and automated tests.
- Added configurable MySQL persistence using SQLAlchemy, with environment-based configuration and a MySQL repository.
- Integrated Alembic migrations for device and alert tables and the optional device location column.