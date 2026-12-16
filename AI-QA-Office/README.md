# AI QA Office

===========
AI QA Office is a local-first QA analysis workspace with ten distinct agents. Ahmed (Business Analyst), Nora (Requirements Analyst), Adam (QA Engineer), and Sara (QA Reviewer) run the core workflow sequentially. Daniel (Test Data Specialist), Omar (API & Integration Tester), Maya (UI & Functional Tester), Ryan (Test Automation Engineer), and Ziad (Defect & Root Cause Analyst) run only when story and core outputs match their expertise. Alex (QA Lead & Coverage Auditor) collects the results and runs the final coverage audit. When Gemini is not configured, the app labels its rule-based output as a demo and marks agents as skipped; it does not claim mock output is AI-generated.

## Run on Windows

From Command Prompt, open the project folder and run:

```bat
venv\Scripts\activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```
To enable Gemini, open the existing root `.env` file and enter your key after `GEMINI_API_KEY=`. Do not copy or overwrite this file. The dashboard checks for a newly added key automatically while status is `Not Configured`, then tests model access; the retry button can also run the test manually. Keys are read only by the backend and are never sent to the browser or returned by an endpoint. The default `gemini-3.5-flash-lite` model is documented by Google as stable with free-of-charge standard input/output tokens. The app does not enable billing or use paid-only tools; if Google's free quota is exhausted, the workflow reports the quota error and does not fall back to another paid model. Successful analyses save the provider-reported per-agent request and token usage when returned by the SDK.

Open <http://127.0.0.1:8000>. The API reference is at <http://127.0.0.1:8000/docs>.

## Data and privacy

Analysis records are stored in the local SQLite database at `data/ai_qa_office.db`. The app does not connect to company databases or systems. When Gemini is enabled, the submitted title and story and each agent's workflow context are sent to the Google Gemini API. Use only data approved for that service. Any future company-system connection must use an authorized API or approved browser integration, starting with read-only permissions.

## API

- `GET /api/health` reports app and Gemini configuration status.
- `POST /api/gemini/test` securely checks key availability, model access, and content-generation support. Its response never contains the key or raw provider errors.
- `GET /api/agents` returns agent roles and current status.
- `GET /api/analyses` lists recent local analyses.
- `GET /api/analyses/{id}` returns one stored analysis.
- `POST /api/analyze` accepts `{ "title": "...", "story": "...", "language": "en" }`. Send a stable `X-Request-ID` for retries; successful and partial results are deduplicated by that ID and responses echo it in the header/body.
- A later-agent failure returns a sanitized error plus any completed agent outputs and saves those partial results to local history. A persistence failure returns the completed output with a request ID so it is not silently discarded.
