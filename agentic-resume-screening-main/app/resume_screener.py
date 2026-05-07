import json
import re
from pathlib import Path
from typing import Any


KNOWN_SKILLS = {
    "python",
    "java",
    "javascript",
    "typescript",
    "sql",
    "mysql",
    "postgresql",
    "mongodb",
    "fastapi",
    "django",
    "flask",
    "react",
    "angular",
    "node.js",
    "nodejs",
    "html",
    "css",
    "aws",
    "azure",
    "gcp",
    "docker",
    "kubernetes",
    "jenkins",
    "git",
    "github",
    "gitlab",
    "ci/cd",
    "devops",
    "machine learning",
    "deep learning",
    "nlp",
    "data analysis",
    "pandas",
    "numpy",
    "scikit-learn",
    "tensorflow",
    "pytorch",
    "linux",
    "rest api",
    "microservices",
}

SKILL_ALIASES = {
    "nodejs": "node.js",
    "ci cd": "ci/cd",
    "restful api": "rest api",
}

RELATED_SKILLS = {
    "ci/cd": {"devops", "jenkins", "gitlab"},
    "devops": {"ci/cd", "docker", "kubernetes", "jenkins"},
    "machine learning": {"deep learning", "nlp", "scikit-learn", "tensorflow", "pytorch"},
    "rest api": {"fastapi", "flask", "django", "microservices"},
}


def _normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _normalize_skill(skill: str) -> str:
    skill = _normalize_whitespace(skill.lower())
    return SKILL_ALIASES.get(skill, skill)


def _extract_email(text: str) -> str | None:
    match = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", text)
    return match.group(0) if match else None


def _extract_phone(text: str) -> str | None:
    match = re.search(r"(\+?\d[\d\-\s]{8,}\d)", text)
    return _normalize_whitespace(match.group(1)) if match else None


def _extract_name(text: str) -> str | None:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines[:6]:
        if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{2,}", line) and "resume" not in line.lower():
            return line
    return None


def _extract_education(text: str) -> str | None:
    patterns = [
        r"(Bachelor(?:'s)?[^,\n]*)",
        r"(Master(?:'s)?[^,\n]*)",
        r"(B\.Tech[^,\n]*)",
        r"(M\.Tech[^,\n]*)",
        r"(B\.E\.[^,\n]*)",
        r"(M\.E\.[^,\n]*)",
        r"(MBA[^,\n]*)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return _normalize_whitespace(match.group(1))
    return None


def _extract_experience_years(text: str) -> int | None:
    matches = re.findall(r"(\d+)\+?\s+years?", text, re.IGNORECASE)
    if not matches:
        return None
    return max(int(value) for value in matches)


def _extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    found = set()
    for skill in KNOWN_SKILLS:
        if re.search(r"\b" + re.escape(skill) + r"\b", lowered):
            found.add(_normalize_skill(skill))
    return sorted(found)


def _extract_certifications(text: str) -> list[str]:
    certifications = set()
    for line in text.splitlines():
        line = line.strip()
        if line and re.search(r"certif|aws certified|azure certified|google cloud", line, re.IGNORECASE):
            certifications.add(_normalize_whitespace(line))
    return sorted(certifications)


def parse_resume_text(text: str) -> str:
    candidate = {
        "name": _extract_name(text),
        "email": _extract_email(text),
        "phone": _extract_phone(text),
        "education": _extract_education(text),
        "work_experience": _extract_experience_years(text),
        "skills": _extract_skills(text),
        "certifications": _extract_certifications(text),
    }
    return json.dumps(candidate)


def parse_job_description_text(text: str) -> str:
    range_match = re.search(r"(\d+)\s*-\s*(\d+)\s+years?", text, re.IGNORECASE)
    plus_match = re.search(r"(\d+)\+?\s+years?", text, re.IGNORECASE)

    min_experience = None
    max_experience = None
    if range_match:
        min_experience = int(range_match.group(1))
        max_experience = int(range_match.group(2))
    elif plus_match:
        min_experience = int(plus_match.group(1))
        max_experience = min_experience + 3

    jd = {
        "min_work_experience": min_experience,
        "max_work_experience": max_experience,
        "skills": _extract_skills(text),
    }
    return json.dumps(jd)


def _ensure_dict(payload: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(payload, dict):
        return payload
    return json.loads(payload)


def evaluate_candidate_fit(candidate_details: str | dict[str, Any], jd_details: str | dict[str, Any]) -> str:
    candidate = _ensure_dict(candidate_details)
    jd = _ensure_dict(jd_details)

    candidate_skills = {_normalize_skill(skill) for skill in candidate.get("skills", [])}
    jd_skills = [_normalize_skill(skill) for skill in jd.get("skills", [])]

    matched_skills = []
    for skill in jd_skills:
        related = RELATED_SKILLS.get(skill, set())
        if skill in candidate_skills or candidate_skills.intersection(related):
            matched_skills.append(skill)

    skill_match_percentage = round((len(matched_skills) / len(jd_skills)) * 100) if jd_skills else 0

    experience = candidate.get("work_experience")
    min_experience = jd.get("min_work_experience")
    max_experience = jd.get("max_work_experience")
    experience_ok = True
    experience_score = 50
    if experience is not None and min_experience is not None and max_experience is not None:
        experience_ok = (min_experience - 2) <= experience <= (max_experience + 2)
        if experience_ok:
            experience_score = 100
        else:
            nearest_bound = min_experience if experience < min_experience else max_experience
            gap = abs(experience - nearest_bound)
            experience_score = max(0, 100 - (gap * 20))
    elif min_experience is not None:
        experience_ok = experience is not None and experience >= (min_experience - 2)
        experience_score = 100 if experience_ok else 40

    fit_score = round((skill_match_percentage * 0.75) + (experience_score * 0.25))

    if skill_match_percentage >= 55 and experience_score >= 60:
        candidate_status = "Selected"
    elif skill_match_percentage >= 25 or experience_score >= 50:
        candidate_status = "Consider"
    else:
        candidate_status = "Rejected"

    result = {
        "candidate_status": candidate_status,
        "reason": (
            f"The candidate matches {len(matched_skills)} of {len(jd_skills)} required skills, "
            f"which results in a {skill_match_percentage}% skill match. "
            f"The extracted experience is {experience if experience is not None else 'not available'} years, "
            f"and it {'fits' if experience_ok else 'is close to but does not fully fit'} the expected experience range. "
            f"The overall fit score is {fit_score}%."
        ),
        "matched_skills": matched_skills,
        "skill_match_percentage": skill_match_percentage,
        "experience": experience,
        "experience_score": experience_score,
        "fit_score": fit_score,
    }
    return json.dumps(result)


def rank_candidates(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        results,
        key=lambda item: (
            item.get("evaluation", {}).get("candidate_status") == "Selected",
            item.get("evaluation", {}).get("skill_match_percentage", 0),
            item.get("evaluation", {}).get("experience") or -1,
        ),
        reverse=True,
    )


def find_resume_files(dataset_dir: str | Path) -> list[Path]:
    root = Path(dataset_dir)
    return sorted(root.rglob("*.pdf"))
