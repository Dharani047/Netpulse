# NetPulse

A small FastAPI network-monitoring architecture exercise. It does not ping devices or persist data.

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

All data is held in one process and disappears when it restarts. Multiple server workers do not share state.

## Tests and architecture

```bash
python -m pytest -q
```

Routes validate requests and translate errors into HTTP responses. The service enforces business rules and detects transitions. The repository owns in-memory device and alert storage; the event function creates and saves an offline alert. These layers run as one deployable modular monolith, not separate services. A future database repository can implement the same methods and be injected into `DeviceService`, leaving its business rules unchanged; a real persistent implementation would also need appropriate transaction and concurrency handling.