import asyncio
import os
from dataclasses import asdict, dataclass
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .drive_service import DriveClient, DriveFile
from .parser import extract_text
from .summarizer import SummarizationError, summarize_text


app = FastAPI(title="Drive Document Summarizer")
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

LAST_SUMMARIES: List["SummaryResult"] = []


@dataclass
class SummaryResult:
    filename: str
    summary: str
    link: str


def _load_drive_client() -> DriveClient:
    credentials_path = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")
    token_path = os.getenv("GOOGLE_TOKEN_PATH", "token.json")
    return DriveClient(credentials_path=credentials_path, token_path=token_path)


async def build_summaries(folder_id: str) -> List[SummaryResult]:
    drive = _load_drive_client()
    files = drive.list_supported_files(folder_id)
    if not files:
        raise HTTPException(status_code=404, detail="No supported files found in folder.")

    results: List[SummaryResult] = []
    loop = asyncio.get_running_loop()

    async def process_file(file: DriveFile) -> None:
        local_path, name = await loop.run_in_executor(None, drive.download_file, file)
        text = await loop.run_in_executor(None, extract_text, local_path)
        summary = await loop.run_in_executor(
            None,
            lambda: summarize_text(
                text,
                api_key=os.getenv("OPENAI_API_KEY"),
                model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"),
            ),
        )
        results.append(SummaryResult(filename=name, summary=summary, link=f"https://drive.google.com/file/d/{file.id}"))

    await asyncio.gather(*(process_file(f) for f in files))
    return results


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "summaries": LAST_SUMMARIES, "error": None},
    )


@app.post("/summaries", response_class=HTMLResponse)
async def generate_summaries(request: Request):
    folder_id = os.getenv("GOOGLE_FOLDER_ID")
    if not folder_id:
        raise HTTPException(
            status_code=500,
            detail="GOOGLE_FOLDER_ID environment variable is not set.",
        )
    try:
        summaries = await build_summaries(folder_id)
        global LAST_SUMMARIES
        LAST_SUMMARIES = summaries
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "summaries": summaries, "error": None},
        )
    except (SummarizationError, HTTPException) as exc:
        raise exc
    except Exception as exc:  # noqa: BLE001
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "summaries": [], "error": str(exc)},
        )


@app.get("/download", response_class=StreamingResponse)
async def download_csv():
    if not LAST_SUMMARIES:
        raise HTTPException(status_code=400, detail="No summaries available. Generate first.")

    import csv
    import io

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=["filename", "summary", "link"])
    writer.writeheader()
    for item in LAST_SUMMARIES:
        writer.writerow(asdict(item))
    buffer.seek(0)
    headers = {"Content-Disposition": "attachment; filename=summaries.csv"}
    return StreamingResponse(iter([buffer.read()]), media_type="text/csv", headers=headers)


@app.get("/health")
async def health():
    return {"status": "ok"}

