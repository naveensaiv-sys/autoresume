"""Load applicant profile from environment and knowledge files."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"


@dataclass
class ApplicantProfile:
    first_name: str = ""
    last_name: str = ""
    full_name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""
    portfolio: str = ""
    work_authorization: str = "Authorized to work in the US"
    requires_sponsorship: str = "No"
    salary_expectation: str = "Open to discussion"
    years_experience: str = "5"
    why_this_role: str = ""
    why_good_fit: str = ""
    cover_letter: str = ""
    resume_text: str = ""
    extra_answers: dict[str, str] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.full_name or f"{self.first_name} {self.last_name}".strip()


def _parse_preferences(text: str) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for line in text.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        mapping[key.strip().lower()] = value.strip()
    return mapping


def _extract_name_from_resume(resume_text: str) -> tuple[str, str, str]:
    for line in resume_text.splitlines():
        stripped = line.strip().lstrip("#").strip()
        if not stripped or "@" in stripped or "|" in stripped:
            continue
        if re.match(r"^[A-Za-z .'-]{3,60}$", stripped):
            parts = stripped.split()
            if len(parts) >= 2:
                return parts[0], " ".join(parts[1:]), stripped
            return stripped, "", stripped
    return "", "", ""


def load_profile(
    cover_letter: str = "",
    application_answers: str = "",
    resume_text: str = "",
) -> ApplicantProfile:
    load_dotenv(PROJECT_ROOT / ".env")

    resume_path = KNOWLEDGE_DIR / "resume.txt"
    prefs_path = KNOWLEDGE_DIR / "user_preference.txt"

    if not resume_text and resume_path.exists():
        resume_text = resume_path.read_text(encoding="utf-8")

    prefs = {}
    if prefs_path.exists():
        prefs = _parse_preferences(prefs_path.read_text(encoding="utf-8"))

    first = os.getenv("APPLICANT_FIRST_NAME", "")
    last = os.getenv("APPLICANT_LAST_NAME", "")
    full = os.getenv("APPLICANT_FULL_NAME", "")

    if not first and not full and resume_text:
        first, last, full = _extract_name_from_resume(resume_text)

    profile = ApplicantProfile(
        first_name=first,
        last_name=last,
        full_name=full or prefs.get("candidate", ""),
        email=os.getenv("APPLICANT_EMAIL", ""),
        phone=os.getenv("APPLICANT_PHONE", ""),
        location=os.getenv("APPLICANT_LOCATION", prefs.get("location", "")),
        linkedin=os.getenv("APPLICANT_LINKEDIN", ""),
        github=os.getenv("APPLICANT_GITHUB", ""),
        portfolio=os.getenv("APPLICANT_PORTFOLIO", ""),
        work_authorization=os.getenv(
            "APPLICANT_WORK_AUTH", prefs.get("work authorization", "Authorized to work in the US")
        ),
        requires_sponsorship=os.getenv("APPLICANT_REQUIRES_SPONSORSHIP", "No"),
        salary_expectation=os.getenv(
            "APPLICANT_SALARY", prefs.get("salary preference", "Open to discussion")
        ),
        years_experience=os.getenv(
            "APPLICANT_YEARS_EXPERIENCE", prefs.get("years of experience", "5")
        ),
        cover_letter=cover_letter,
        resume_text=resume_text,
    )

    if application_answers:
        profile.why_this_role = _extract_answer(application_answers, "why do you want")
        profile.why_good_fit = _extract_answer(application_answers, "why are you a good fit")
        profile.extra_answers = _parse_qa_block(application_answers)

    return profile


def _extract_answer(text: str, question_prefix: str) -> str:
    lines = text.splitlines()
    capture = False
    chunks: list[str] = []
    for line in lines:
        lower = line.lower().strip()
        if lower.startswith("##") or lower.startswith("**"):
            heading = lower.strip("#* ").rstrip("*")
            if question_prefix in heading:
                capture = True
                continue
            if capture:
                break
        elif capture:
            chunks.append(line)
    return "\n".join(chunks).strip()


def _parse_qa_block(text: str) -> dict[str, str]:
    answers: dict[str, str] = {}
    current_q = ""
    current_a: list[str] = []
    for line in text.splitlines():
        if line.startswith("## ") or line.startswith("**"):
            if current_q and current_a:
                answers[current_q.lower()] = "\n".join(current_a).strip()
            current_q = line.strip("#* ").rstrip("*").strip()
            current_a = []
        elif current_q:
            current_a.append(line)
    if current_q and current_a:
        answers[current_q.lower()] = "\n".join(current_a).strip()
    return answers


def answer_for_question(profile: ApplicantProfile, question: str) -> str:
    q = question.lower().strip()
    if any(k in q for k in ("first name", "given name")):
        return profile.first_name
    if any(k in q for k in ("last name", "family name", "surname")):
        return profile.last_name
    if "full name" in q or q == "name":
        return profile.name
    if "email" in q:
        return profile.email
    if "phone" in q or "mobile" in q:
        return profile.phone
    if "linkedin" in q:
        return profile.linkedin
    if "github" in q or "portfolio" in q or "website" in q:
        return profile.github or profile.portfolio
    if "location" in q or "city" in q:
        return profile.location
    if "salary" in q or "compensation" in q:
        return profile.salary_expectation
    if "authorized" in q or "work authorization" in q or "eligible to work" in q:
        return profile.work_authorization
    if "sponsor" in q or "visa" in q:
        return profile.requires_sponsorship
    if "years" in q and "experience" in q:
        return profile.years_experience
    if "cover letter" in q:
        return profile.cover_letter
    if "why" in q and "role" in q:
        return profile.why_this_role or profile.cover_letter[:500]
    if "why" in q and ("fit" in q or "qualified" in q):
        return profile.why_good_fit or profile.cover_letter[:500]
    for key, value in profile.extra_answers.items():
        if key in q or q in key:
            return value
    return profile.why_good_fit or profile.cover_letter[:400] or "See attached resume."
