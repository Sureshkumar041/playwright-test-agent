# playwright-poc

POC for a 3-step agent (PLAN → DEVELOP → EXECUTE) that uses Claude + Playwright to
generate and run UI tests. **Phase 1:** project setup and the page reader only.

## Setup

```bash
# from the project root
source .venv/bin/activate
pip install -r backend/requirements.txt
playwright install chromium

cd backend
cp .env.example .env   # then edit values
```

## Page reader

Run from `backend/`:

```bash
python -m agent.page_reader --url https://demo.playwright.dev/todomvc/
python -m agent.page_reader --url https://demo.playwright.dev/todomvc/ --save   # writes output/snapshots/<timestamp>_<host>.json
python -m agent.page_reader --url <url> --auth                                  # uses auth.json
```

For pages behind a login, create `backend/auth.json` once by logging in manually:

```bash
cd backend
playwright codegen --save-storage=auth.json <url>
```

## API

Run from `backend/` (host, port, reload and the allowed frontend origin come from `.env`):

```bash
python api.py                        # http://127.0.0.1:8100 by default
FAKE_AI=true python api.py           # no Claude calls: plan/script come from fixtures/fake_run/
```

`uvicorn api:app --port 8100` still works too (then uvicorn's own options apply).

## Frontend

Run from `frontend/` (host, port and the API URL come from `.env.local`):

```bash
cp .env.local.example .env.local      # FRONTEND_HOST, FRONTEND_PORT, NEXT_PUBLIC_API_URL
npm install
npm run dev                           # http://127.0.0.1:3000 by default
npm run build && npm run start        # production
```

`NEXT_PUBLIC_API_URL` is built into the app, so rebuild after changing it.

**CORS:** `FRONTEND_ORIGIN` in `backend/.env` must be exactly the address you open in the
browser, `http://<FRONTEND_HOST>:<FRONTEND_PORT>`; otherwise the browser blocks every API
call. `localhost` and `127.0.0.1` count as different origins: with the defaults
(`FRONTEND_HOST=127.0.0.1`, `FRONTEND_ORIGIN=http://localhost:3000`), open
http://localhost:3000, or set `FRONTEND_ORIGIN=http://127.0.0.1:3000` and open that.

## Tests

```bash
cd backend
pytest
```
