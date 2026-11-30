# NetPulse Frontend

React + TypeScript + Vite dashboard for the FastAPI service in the repository root.

## Run locally

From `frontend/`, install dependencies and start Vite:

```bash
npm install
npm run dev
```

The dashboard is available at http://localhost:5173. Start the backend separately from the repository root with `uvicorn app.main:app --reload`; it listens on http://localhost:8000. Set `VITE_API_BASE_URL` in `.env` to point the frontend at another API URL. FastAPI allows the local Vite development origins for credentialed requests.

The dashboard reads `/health`, `/devices/summary`, `/devices`, and `/alerts`, and registers devices or changes their status through the existing API routes.
