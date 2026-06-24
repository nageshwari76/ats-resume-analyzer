"""
keyword_extractor.py
Extracts skills, sections, and other structured signals from resume/JD text.
"""
import re

# A curated skills list covering common tech + general professional skills.
# This is intentionally broad — real ATS systems use much larger taxonomies,
# but this gives solid coverage for a portfolio project and is easy to extend.
SKILLS_DB = {
    # Programming languages
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "golang",
    "rust", "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "sql",
    "html", "css", "bash", "shell scripting",

    # Frameworks / libraries
    "react", "angular", "vue", "node.js", "nodejs", "express", "django",
    "flask", "fastapi", "spring", "spring boot", ".net", "tensorflow",
    "pytorch", "keras", "scikit-learn", "pandas", "numpy", "next.js",
    "redux", "graphql", "rest api", "rest apis",

    # Databases
    "mysql", "postgresql", "mongodb", "redis", "sqlite", "oracle",
    "dynamodb", "cassandra", "elasticsearch", "firebase",

    # Cloud / DevOps
    "aws", "azure", "gcp", "google cloud", "docker", "kubernetes",
    "terraform", "jenkins", "ci/cd", "git", "github", "gitlab",
    "linux", "nginx", "ansible", "devops",

    # Data / ML
    "machine learning", "deep learning", "data analysis", "data science",
    "nlp", "natural language processing", "computer vision", "etl",
    "big data", "spark", "hadoop", "tableau", "power bi", "excel",

    # Project / process
    "agile", "scrum", "kanban", "jira", "confluence", "project management",
    "product management", "stakeholder management",

    # Soft skills
    "leadership", "communication", "teamwork", "problem solving",
    "critical thinking", "time management", "collaboration",
    "presentation skills", "mentoring",
}

# Standard resume sections that ATS systems typically look for.
# Missing sections often hurt ATS parseability scores.
EXPECTED_SECTIONS = {
    "experience": [r"\bexperience\b", r"\bwork history\b", r"\bemployment\b"],
    "education": [r"\beducation\b", r"\bacademic\b"],
    "skills": [r"\bskills\b", r"\btechnical skills\b", r"\bcore competencies\b"],
    "contact": [r"\b\w+@\w+\.\w+\b"],  # presence of an email address
    "summary": [r"\bsummary\b", r"\bobjective\b", r"\bprofile\b"],
}


def normalize_text(text: str) -> str:
    """Lowercase and collapse whitespace for consistent matching."""
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text


def extract_skills(text: str) -> set:
    """
    Find which known skills appear in the given text.
    Uses word-boundary matching so 'r' doesn't match inside 'react', etc.
    """
    normalized = normalize_text(text)
    found = set()

    for skill in SKILLS_DB:
        # Escape special regex chars (e.g. "c++", "node.js")
        pattern = r"(?<![\w.+#-])" + re.escape(skill) + r"(?![\w.+#-])"
        if re.search(pattern, normalized):
            found.add(skill)

    return found


def detect_sections(text: str) -> dict:
    """
    Check which standard resume sections are present.
    Returns a dict of {section_name: True/False}.
    """
    normalized = normalize_text(text)
    results = {}

    for section, patterns in EXPECTED_SECTIONS.items():
        results[section] = any(re.search(p, normalized) for p in patterns)

    return results


def extract_years_of_experience(text: str) -> int:
    """
    Best-effort extraction of total years of experience mentioned in text,
    e.g. '5+ years of experience' or '3 years experience'.
    Returns the highest number found, or 0 if none found.
    """
    normalized = normalize_text(text)
    matches = re.findall(r"(\d+)\+?\s*years?\s*(?:of)?\s*experience", normalized)
    years = [int(m) for m in matches]
    return max(years) if years else 0


def extract_email(text: str):
    """Extract the first email address found, if any."""
    match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    return match.group(0) if match else None


def extract_phone(text: str):
    """Extract a phone number if present (loose pattern, covers common formats)."""
    match = re.search(r"(\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}", text)
    return match.group(0) if match else None
