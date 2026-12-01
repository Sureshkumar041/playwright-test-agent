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

## Tests

```bash
cd backend
pytest
```
