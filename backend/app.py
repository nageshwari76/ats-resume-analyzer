"""
app.py
FastAPI application exposing the ATS resume analyzer API.

Run with:
    uvicorn app:app --reload --port 8000

Then visit http://127.0.0.1:8000/docs for interactive API docs.
"""
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from parser import extract_text
from scorer import analyze

app = FastAPI(
    title="ATS Resume Analyzer",
    description="Upload a resume and a job description to get an ATS match score and improvement suggestions.",
    version="1.0.0",
)

# Allow the frontend (served separately or via file://) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"status": "ok", "message": "ATS Resume Analyzer API is running. Visit /docs for usage."}


@app.post("/analyze")
async def analyze_resume(
    resume_file: UploadFile = File(..., description="Resume file (PDF, DOCX, or TXT)"),
    job_description: str = Form(..., description="Job description text"),
):
    """
    Accepts a resume file and a job description string.
    Returns an ATS match score breakdown with suggestions.
    """
    if not job_description or not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")

    file_bytes = await resume_file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded resume file is empty.")

    try:
        resume_text = extract_text(resume_file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not resume_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Could not extract any text from the resume. "
                   "If this is a scanned/image-based PDF, try a text-based version instead.",
        )

    result = analyze(resume_text, job_description)
    return result


# Serve the frontend static files (optional convenience: lets you run
# everything from one server at http://127.0.0.1:8000/app)
app.mount("/app", StaticFiles(directory="../frontend", html=True), name="frontend")
