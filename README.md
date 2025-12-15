# Document Summarizer (Google Drive)

Simple FastAPI app that pulls documents from a Google Drive folder, extracts text, and summarizes the content with OpenAI.

## Features
- OAuth2 Google Drive integration (read-only)
- Supports PDF, DOCX, TXT, and Google Docs (exported to DOCX)
- FastAI web UI: fetch & summarize, view table, download CSV
- Health check at `/health`

## Setup
1) Clone this repo and install deps (Python 3.10+ recommended):
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Google OAuth credentials:
- Create OAuth client credentials (Desktop) in Google Cloud Console.
- Download `credentials.json` into the project root.
- First run will open a browser to authorize and will create `token.json`.

3) Environment variables:
```bash
export GOOGLE_FOLDER_ID="your_drive_folder_id"
export OPENAI_API_KEY="sk-..."
# optional
export OPENAI_MODEL="gpt-3.5-turbo"
export GOOGLE_CREDENTIALS_PATH="credentials.json"
export GOOGLE_TOKEN_PATH="token.json"
```

## Run
```bash
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000 and click "Fetch & Summarize".

## Console-only mode (optional)
You can call the core logic without the UI:
```bash
python - <<'PY'
import asyncio, os
from app.main import build_summaries
os.environ["GOOGLE_FOLDER_ID"] = "<folder_id>"
async def main():
    results = await build_summaries(os.environ["GOOGLE_FOLDER_ID"])
    for r in results:
        print(r.filename, "-", r.summary[:120], "...")
asyncio.run(main())
PY
```

## Notes
- API keys are read from environment; never hardcode secrets.
- The app keeps the most recent summaries in memory for CSV download.
- Parsing uses PyMuPDF for PDFs, python-docx for DOCX, and plain text for TXT.

