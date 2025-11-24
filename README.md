# Code Writer Agent

## Overview
This repo hosts a short-form RAG agent that turns your internal documentation into stronger code suggestions. The agent ingests curated docs from `data/`, stores embeddings inside `chroma_db/`, and then answers prompts either through the CLI (`main.py`) or REST (`api.py`). Because every answer is grounded in your own knowledge base, it delivers custom scaffolds, migration helpers, and targeted fixes instead of generic boilerplate.

## Repository Layout
- `api.py` – FastAPI app with `/ingest`, `/query`, `/health`, and `/` routes.
- `main.py` – CLI entrypoint for running the agent without HTTP.
- `src/ingest.py` – `create_vector_db` utilities; called by CLI and API.
- `src/agent.py` – CodeWriterAgent implementation that turns prompts into files.
- `config.py` – Central configuration (e.g., `DATA_DIR`, model selection, keys).
- `data/` – Source documents. Add subfolders such as `data/docs` before ingesting.
- `chroma_db/` – Generated embeddings (safe to delete/regenerate).
- `op/` – Output directory where generated files are written.
- `.env` – Secrets such as `API_KEY`, `BASE_URL`, and model names (never commit).

## Prerequisites
- Python 3.11+
- [uv](https://github.com/astral-sh/uv) package manager (preferred)
- (Optional) `curl` for quick endpoint tests

## Environment Setup
1. Copy the example environment variables:
   ```bash
   cp .env.example .env
   ```
2. Fill in values for `API_KEY`, `BASE_URL`, `MODEL`, and set `DATA_DIR` (either absolute or relative to the repo) in `config.py`/`.env`.
3. Install dependencies with uv (works off `pyproject.toml` + `uv.lock`):
   ```bash
   uv sync
   ```
   This creates `.venv/` and installs all runtime + dev requirements.

## Running with uv
- **Start the FastAPI server** (auto-reload):
  ```bash
  uv run uvicorn api:app --reload --host 0.0.0.0 --port 8000
  ```
- **Call the CLI agent**:
  ```bash
  uv run python main.py
  ```
- **Run ingestion directly** (if you have a helper script):
  ```bash
  uv run python src/ingest.py
  ```
- **Execute ad-hoc modules** using uv’s virtual env:
  ```bash
  uv run python -m src.agent
  ```

## API Usage
Swagger UI lives at `http://localhost:8000/docs` once the server is running.

### POST /ingest
Loads documents from `os.path.join(DATA_DIR, docs_dir)` and rebuilds the vector store.
```json
{
  "docs_dir": "docs"
}
```
- `404` if that folder does not exist.
- `documents_processed` returns how many files `create_vector_db` ingested.

### POST /query
Pass a natural-language request; the agent writes files into `op/`.
```json
{
  "query": "generate a FastAPI router for CRUD notes"
}
```
Response returns the agent text and a list of new/updated files.

### GET /health
Simple heartbeat for liveness probes.

### GET /
Metadata plus quick links to available endpoints.

## CLI Workflow
When you prefer terminal interactions:
1. Ensure documents are ingested (`uv run uvicorn api:app ...` + POST /ingest, or call the ingestion helper).
2. Run `uv run python main.py` and follow the prompts to submit queries.
3. Results write to `op/` and logs appear in the console.

## Development Notes
- Keep Chroma artifacts out of version control; delete `chroma_db/` if you want a clean rebuild.
- `create_vector_db` should always return an integer count so the API can validate responses.
- Add new documents under `data/` before hitting `/ingest` to avoid `404` errors.
- Use `uv pip install <pkg>` if you add dependencies; `uv.lock` will stay current.

## Troubleshooting
- **404 on /ingest**: confirm the folder `DATA_DIR/dosc_dir` exists.
- **500 ingestion errors**: check logs for `create_vector_db` exceptions; ensure it returns an integer.
- **Cannot reach Swagger at 0.0.0.0**: open `http://127.0.0.1:8000/docs` or `http://localhost:8000/docs` instead.
- **Permission errors on `.env`**: verify the file isn’t read-only and is excluded from version control.

## License
Add your license information here (e.g., MIT, Apache-2.0, proprietary).
