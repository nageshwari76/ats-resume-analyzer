# Scanline — ATS Resume Analyzer

Scores a resume against a job description the way an Applicant Tracking
System (ATS) would, and tells you exactly what to fix.

## What it does

1. Upload a resume (PDF, DOCX, or TXT) and paste a job description.
2. The backend extracts text, identifies skills/keywords, and checks resume
   structure (sections, contact info, etc.).
3. It computes a weighted match score from four signals:

   | Signal | Weight | What it measures |
   |---|---|---|
   | Keyword match | 45% | % of JD-required skills found in the resume |
   | Semantic similarity | 30% | TF-IDF cosine similarity between full texts |
   | Section completeness | 15% | Presence of standard resume sections |
   | Experience match | 10% | Resume's years of experience vs. JD requirement |

4. Returns an overall score plus a breakdown, matched/missing keywords, and
   a list of concrete suggestions.

## Project structure

```
ats-resume-analyzer/
├── backend/
│   ├── app.py                 # FastAPI app & routes
│   ├── parser.py              # PDF/DOCX/TXT text extraction
│   ├── keyword_extractor.py   # skills DB, section detection, regex helpers
│   ├── scorer.py               # scoring logic & suggestion generation
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── style.css
    └── script.js
```

## Running it

**1. Install backend dependencies**

```bash
cd backend
pip install -r requirements.txt
```

**2. Start the API**

```bash
uvicorn app:app --reload --port 8000
```

This also serves the frontend at `http://127.0.0.1:8000/app`, so you can
just open that URL and you're done — skip step 3.

**3. (Optional) Run the frontend separately**

If you'd rather run the frontend on its own (e.g. with VS Code's Live
Server, or `python -m http.server`), just open `frontend/index.html`.
It calls the API at `http://127.0.0.1:8000` (see `API_BASE` in
`script.js` if you need to change the port/host).

**4. Try it**

Visit `http://127.0.0.1:8000/docs` for interactive Swagger docs, or use
the UI to upload a resume + paste a job description and click "Run Scan".

## How the scoring actually works

- **Keyword match** — `keyword_extractor.py` holds a curated set of ~120
  common tech/professional skills. Both resume and JD text are scanned for
  these terms using word-boundary regex (so `r` doesn't falsely match
  inside `react`). The score is the fraction of JD skills also present in
  the resume.
- **Semantic similarity** — `scorer.py` vectorizes both texts with
  scikit-learn's `TfidfVectorizer` and computes cosine similarity. This
  catches topical overlap that exact keyword matching misses.
- **Section completeness** — checks for standard sections (experience,
  education, skills, contact info, summary) via regex. Real ATS parsers
  often fail or score poorly on resumes missing clear section headers.
- **Experience match** — extracts "X years of experience" patterns from
  both texts and compares them.

## Extending it

- **Bigger skills taxonomy**: swap the hardcoded `SKILLS_DB` set in
  `keyword_extractor.py` for a real taxonomy (e.g. ESCO, O*NET, or a
  scraped list) for broader coverage.
- **Better semantic matching**: replace TF-IDF with sentence embeddings
  (`sentence-transformers`) for similarity that understands paraphrasing,
  not just shared vocabulary.
- **Named entity extraction**: use spaCy to pull out job titles, company
  names, and dates more reliably than regex.
- **Resume formatting checks**: detect things like tables, images, or
  multi-column layouts in the PDF that are known to break real ATS
  parsers (pdfplumber gives you layout/position data for this).
- **Persistence**: store scan history per user if you add auth — useful
  for a "track your resume improvements over time" feature.

## Notes

- This is a heuristic approximation of ATS behavior, not a clone of any
  specific commercial product (Workday, Taleo, Greenhouse, etc. all use
  proprietary, undisclosed logic). It's built to be transparent and
  explainable, which is arguably more useful for a portfolio piece anyway.
- Scanned/image-based PDFs won't extract text well since there's no OCR
  step. Add `pytesseract` + `pdf2image` if you want to handle those.
