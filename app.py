import os
from pathlib import Path
import tempfile

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

load_dotenv()

from src.main import run_pipeline

app = FastAPI(title="Contract Comparison Agent")

# Serve the React frontend
app.mount("/static", StaticFiles(directory="app"), name="static")


@app.get("/")
def index():
    return FileResponse("app/index.html")


@app.post("/analyze")
async def analyze(
    original: UploadFile = File(...),
    amendment: UploadFile = File(...),
):
    """Receive two contract images and return the comparison result."""
    allowed = {".jpg", ".jpeg", ".png"}

    def check_ext(upload: UploadFile):
        ext = Path(upload.filename).suffix.lower()
        if ext not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{ext}'. Use JPEG or PNG.",
            )
        return ext

    orig_ext = check_ext(original)
    amend_ext = check_ext(amendment)

    with tempfile.TemporaryDirectory() as tmpdir:
        orig_path = os.path.join(tmpdir, f"original{orig_ext}")
        amend_path = os.path.join(tmpdir, f"amendment{amend_ext}")

        with open(orig_path, "wb") as f:
            f.write(await original.read())
        with open(amend_path, "wb") as f:
            f.write(await amendment.read())

        try:
            result = run_pipeline(orig_path, amend_path)
        except FileNotFoundError as e:
            raise HTTPException(status_code=400, detail=str(e))
        except RuntimeError as e:
            raise HTTPException(status_code=502, detail=str(e))

    return JSONResponse(content=result.model_dump())
