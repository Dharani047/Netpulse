# NetPulse

A FastAPI network-monitoring architecture exercise with in-memory and SQL database backends. Device probes are simulated and do not contact devices.

## Setup and start

From the project root on Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Select `.venv` with **Python: Select Interpreter** in VS Code. Open http://127.0.0.1:8000/docs for Swagger UI or http://127.0.0.1:8000/openapi.json for the API schema. FastAPI generates this schema from the route definitions, response codes, and Pydantic models.

## Swagger walkthrough

Restart the server for a clean state, then use **Try it out** on `POST /devices` with:

```json
{
  "device_id": "RTR-101",
  "name": "Branch Router",
  "device_type": "router",
  "ip_address": "192.168.10.1",
  "status": "online"
}
```

Expect 201. For `PATCH /devices/{device_id}/status`, enter `RTR-101` and submit `{"status": "offline"}` twice; both responses should be 200. `GET /alerts` then returns exactly one alert. Registering the same ID again returns 409. Invalid fields return 422 and missing devices return 404.

The default in-memory backend holds data in one process and loses it on restart. Multiple workers do not share that state.

`GET /devices/summary` reports device counts and sorted unique types. `GET /devices/{device_id}/probe` performs a simulated check without changing the device or creating an alert. Compare sequential and concurrent simulated probes with:

```bash
python -m examples.async_probe_demo
```

## MongoDB

Install the requirements, copy `.env.example` to `.env`, ensure MongoDB is reachable at `MONGODB_URI`, and set `REPOSITORY_BACKEND=mongo`. Configure `MONGODB_DB_NAME`, `DEVICES_COLLECTION`, and `ALERTS_COLLECTION` as needed, then start the app with `uvicorn app.main:app --reload`. Startup creates the collections and indexes idempotently; the unique device index prevents duplicate IDs, and alerts are indexed by device and timestamp. The MongoClient is closed during application shutdown.

MongoDB stores device IP addresses as strings and alert timestamps as BSON dates. The optional `location` field defaults to `None` when reading older documents. See [migrations/MangoDB/README.md](migrations/MangoDB/README.md) for index verification and the document shape.

## MySQL and Alembic

Copy `.env.example` to `.env`, create the database and user, and set `REPOSITORY_BACKEND=mysql`:

```bash
cp .env.example .env
mysql -u root -p -e "CREATE DATABASE netpulse_db CHARACTER SET utf8mb4; CREATE USER 'netpulse_user'@'localhost' IDENTIFIED BY 'change_me'; GRANT ALL PRIVILEGES ON netpulse_db.* TO 'netpulse_user'@'localhost';"
```

Update `.env` if credentials differ. Apply and inspect migrations:

```bash
alembic upgrade head
alembic current
alembic downgrade -1
alembic upgrade head
```

The included revisions already create `devices` and `alerts`, then add the optional `location` column to `devices`. To render SQL without connecting to MySQL:

```bash
alembic upgrade head --sql
```

Start the persistent API with:

```bash
REPOSITORY_BACKEND=mysql uvicorn app.main:app --reload
```

Test the same `/devices`, `/devices/{device_id}/status`, and `/alerts` flow as Swagger. Rows remain in MySQL across uvicorn restarts.

For a local SQLite database instead, set the database URL for migrations and the API:

```bash
export DATABASE_URL=sqlite:///./netpulse.db
export REPOSITORY_BACKEND=sqlite
alembic upgrade head
uvicorn app.main:app --reload
```

`DATABASE_URL` takes precedence over the individual `MYSQL_*` settings. Database files and local environment files are ignored by Git.

## Request tracing

Responses include an `X-Request-ID`. A supplied ID containing up to 64 letters, digits, underscores, or hyphens is retained; otherwise a new ID is generated. JSON logs include request IDs and mask sensitive fields. Do not log request bodies, passwords, tokens, or database URLs.

## Tests and architecture

```bash
python -m pytest -q
```

Routes validate requests and translate errors into HTTP responses. The service enforces business rules and detects transitions. Repositories implement a shared contract for device and alert storage; the event function creates an offline alert. Database sessions commit once per successful request and roll back on failure. These layers run as one deployable modular monolith, not separate services.