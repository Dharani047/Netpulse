# Async SQLAlchemy and MySQL Lab

This standalone lab demonstrates FastAPI with SQLAlchemy 2.0's async API, `aiomysql`, Pydantic v2, explicit transactions, eager relationship loading, and integration tests. It does not replace the synchronous NetPulse application in the repository root.

## Install and run with SQLite

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r sqlalchemy_mysql_lab/requirements.txt
uvicorn sqlalchemy_mysql_lab.fastapi_sqlalchemy_lab:app --reload
```

Without `DATABASE_URL`, the lab uses `sqlite+aiosqlite:///./netpulse_lab.db`. The app creates its tables at startup. Browse to http://127.0.0.1:8000/docs to try the endpoints.

## Run with MySQL 8

Start a disposable local MySQL instance with Docker:

```bash
docker run -d --name netpulse-lab-mysql \
  -e MYSQL_ROOT_PASSWORD=rootpass \
  -e MYSQL_DATABASE=netpulse_db \
  -e MYSQL_USER=netpulse_user \
  -e MYSQL_PASSWORD=netpulse_pass \
  -p 3306:3306 \
  mysql:8.0 --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
```

Then configure and start the app:

```bash
export DATABASE_URL="mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_db?charset=utf8mb4"
uvicorn sqlalchemy_mysql_lab.fastapi_sqlalchemy_lab:app --host 0.0.0.0 --port 8000 --reload
```

For an existing local MySQL server, create a database and user, then set `DATABASE_URL` to that server's async SQLAlchemy URL. The `cryptography` dependency supports MySQL 8's default authentication methods.

## Exercise the API

```bash
curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{"hostname":"edge-sw-01","ip_address":"192.168.10.1"}'

curl -X POST http://127.0.0.1:8000/devices \
  -H "Content-Type: application/json" \
  -d '{"hostname":"edge-sw-01","ip_address":"192.168.10.1"}'

curl -X PATCH "http://127.0.0.1:8000/devices/1/status?new_status=MAINTENANCE"
curl http://127.0.0.1:8000/devices
```

The first request creates a device and initial alert atomically; the duplicate returns 409. The status update appends a warning alert in the same transaction. Device responses eager-load alerts with `selectinload` to avoid async lazy-loading errors during serialization.

## Tests

Run the integration suite against an isolated SQLite file:

```bash
python -m pytest sqlalchemy_mysql_lab/test_fastapi_sqlalchemy.py -v
```

To run it against a dedicated MySQL test database, create that database and set `TEST_DATABASE_URL`:

```bash
export TEST_DATABASE_URL="mysql+aiomysql://netpulse_user:netpulse_pass@127.0.0.1:3306/netpulse_test_db?charset=utf8mb4"
python -m pytest sqlalchemy_mysql_lab/test_fastapi_sqlalchemy.py -v
```

The tests drop and recreate their configured schema. Use a disposable test database, never a production database.

## Experiments

- Change `expire_on_commit=False` in the session factory and observe how accessing ORM attributes after commit behaves.
- Remove `selectinload` from a response query and observe why eager loading is needed when serializing nested schemas with async SQLAlchemy.