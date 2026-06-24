"""
scorer.py
Combines keyword overlap, semantic similarity, and structure checks
into a single weighted ATS match score.
"""
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from keyword_extractor import (
    extract_skills,
    detect_sections,
    extract_years_of_experience,
    extract_email,
    extract_phone,
)

# Weights for each scoring component. Must sum to 1.0.
WEIGHTS = {
    "keyword_match": 0.45,
    "semantic_similarity": 0.30,
    "section_completeness": 0.15,
    "experience_match": 0.10,
}


def compute_keyword_score(resume_skills: set, jd_skills: set) -> tuple:
    """
    Score based on what fraction of JD-required skills appear in the resume.
    Returns (score_0_to_100, matched_skills, missing_skills).
    """
    if not jd_skills:
        # No identifiable skills in JD — treat as neutral, can't penalize resume
        return 100.0, set(), set()

    matched = resume_skills & jd_skills
    missing = jd_skills - resume_skills
    score = (len(matched) / len(jd_skills)) * 100
    return round(score, 1), matched, missing


def compute_semantic_similarity(resume_text: str, jd_text: str) -> float:
    """
    TF-IDF + cosine similarity between full resume and JD text.
    Captures overall topical overlap beyond just exact skill matches.
    """
    if not resume_text.strip() or not jd_text.strip():
        return 0.0

    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        tfidf_matrix = vectorizer.fit_transform([resume_text, jd_text])
    except ValueError:
        # Happens if vocabulary is empty after stopword removal
        return 0.0

    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    return round(float(similarity) * 100, 1)


def compute_section_score(sections: dict) -> tuple:
    """
    Score based on presence of standard resume sections.
    Returns (score_0_to_100, list_of_missing_sections).
    """
    total = len(sections)
    present = sum(1 for v in sections.values() if v)
    missing = [name for name, found in sections.items() if not found]
    score = (present / total) * 100 if total else 0
    return round(score, 1), missing


def compute_experience_score(resume_years: int, jd_years_required: int) -> float:
    """
    Score based on whether resume meets the JD's stated experience requirement.
    If JD doesn't mention a requirement, treat as fully satisfied (neutral).
    """
    if jd_years_required == 0:
        return 100.0
    if resume_years >= jd_years_required:
        return 100.0
    # Partial credit, scaled down if under-qualified
    return round((resume_years / jd_years_required) * 100, 1)


def analyze(resume_text: str, jd_text: str) -> dict:
    """
    Main entry point: runs all scoring components and returns a full report.
    """
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)

    keyword_score, matched_skills, missing_skills = compute_keyword_score(
        resume_skills, jd_skills
    )
    semantic_score = compute_semantic_similarity(resume_text, jd_text)

    sections = detect_sections(resume_text)
    section_score, missing_sections = compute_section_score(sections)

    resume_years = extract_years_of_experience(resume_text)
    jd_years_required = extract_years_of_experience(jd_text)
    experience_score = compute_experience_score(resume_years, jd_years_required)

    overall_score = (
        keyword_score * WEIGHTS["keyword_match"]
        + semantic_score * WEIGHTS["semantic_similarity"]
        + section_score * WEIGHTS["section_completeness"]
        + experience_score * WEIGHTS["experience_match"]
    )

    # Build actionable suggestions
    suggestions = []
    if missing_skills:
        top_missing = sorted(missing_skills)[:10]
        suggestions.append(
            f"Add these missing keywords if they apply to you: {', '.join(top_missing)}."
        )
    if missing_sections:
        suggestions.append(
            f"Your resume may be missing these standard sections: {', '.join(missing_sections)}. "
            "ATS systems often penalize resumes without clearly labeled sections."
        )
    if not extract_email(resume_text):
        suggestions.append("No email address detected — make sure your contact info is in plain text, not an image.")
    if not extract_phone(resume_text):
        suggestions.append("No phone number detected — double check your contact section is parseable text.")
    if jd_years_required and resume_years < jd_years_required:
        suggestions.append(
            f"The job description asks for {jd_years_required}+ years of experience; "
            f"your resume indicates about {resume_years}. Consider highlighting relevant experience more explicitly."
        )
    if not suggestions:
        suggestions.append("Your resume looks well-aligned with this job description. Nice work!")

    return {
        "overall_score": round(overall_score, 1),
        "breakdown": {
            "keyword_match": keyword_score,
            "semantic_similarity": semantic_score,
            "section_completeness": section_score,
            "experience_match": experience_score,
        },
        "matched_skills": sorted(matched_skills),
        "missing_skills": sorted(missing_skills),
        "sections_found": sections,
        "resume_years_experience": resume_years,
        "jd_years_required": jd_years_required,
        "suggestions": suggestions,
    }
