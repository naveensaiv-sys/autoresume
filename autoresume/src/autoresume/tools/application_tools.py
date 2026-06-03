import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = PROJECT_ROOT / "output" / "applications"
TRACKER_FILE = PROJECT_ROOT / "output" / "application_tracker.json"
JOBS_FILE = PROJECT_ROOT / "jobs.json"


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower())
    return slug.strip("_")[:80] or "application"


class SaveApplicationPackInput(BaseModel):
    company: str = Field(..., description="Company name")
    role: str = Field(..., description="Job title / role")
    job_url: str = Field(default="", description="Original job posting URL")
    job_analysis: str = Field(..., description="Job analysis markdown")
    tailored_resume: str = Field(..., description="Tailored resume markdown")
    cover_letter: str = Field(..., description="Cover letter markdown")
    application_answers: str = Field(
        default="",
        description="Common application question answers markdown",
    )
    match_score: int = Field(default=0, description="Fit score from 0-100")
    status: str = Field(
        default="ready_for_review",
        description="Application status: ready_for_review, submitted, rejected, interview",
    )


class SaveApplicationPackTool(BaseTool):
    name: str = "save_application_pack"
    description: str = (
        "Save a complete job application package (analysis, resume, cover letter, "
        "answers) to disk and log it in the application tracker."
    )
    args_schema: Type[BaseModel] = SaveApplicationPackInput

    def _run(
        self,
        company: str,
        role: str,
        job_analysis: str,
        tailored_resume: str,
        cover_letter: str,
        job_url: str = "",
        application_answers: str = "",
        match_score: int = 0,
        status: str = "ready_for_review",
    ) -> str:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        folder_name = f"{_slugify(company)}_{_slugify(role)}_{timestamp}"
        app_dir = OUTPUT_DIR / folder_name
        app_dir.mkdir(parents=True, exist_ok=True)

        files = {
            "job_analysis.md": job_analysis,
            "tailored_resume.md": tailored_resume,
            "cover_letter.md": cover_letter,
            "application_answers.md": application_answers or "No additional answers generated.",
        }
        for filename, content in files.items():
            (app_dir / filename).write_text(content.strip() + "\n", encoding="utf-8")

        metadata = {
            "company": company,
            "role": role,
            "job_url": job_url,
            "match_score": match_score,
            "status": status,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "folder": str(app_dir.relative_to(PROJECT_ROOT)),
        }
        (app_dir / "metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )

        tracker = {"applications": []}
        if TRACKER_FILE.exists():
            tracker = json.loads(TRACKER_FILE.read_text(encoding="utf-8"))

        tracker["applications"].append(metadata)
        TRACKER_FILE.parent.mkdir(parents=True, exist_ok=True)
        TRACKER_FILE.write_text(json.dumps(tracker, indent=2), encoding="utf-8")

        return (
            f"Application package saved to {app_dir.relative_to(PROJECT_ROOT)}. "
            f"Tracker updated with {company} - {role} (match score: {match_score})."
        )


class ListPendingJobsInput(BaseModel):
    limit: int = Field(default=5, description="Maximum number of jobs to return")


class ListPendingJobsTool(BaseTool):
    name: str = "list_pending_jobs"
    description: str = (
        "List jobs waiting to be processed from jobs.json. "
        "Returns company, role, URL, and description for each pending job."
    )
    args_schema: Type[BaseModel] = ListPendingJobsInput

    def _run(self, limit: int = 5) -> str:
        if not JOBS_FILE.exists():
            return (
                "No jobs.json found. Create jobs.json in the project root with pending jobs."
            )

        jobs = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
        pending = [job for job in jobs if job.get("status", "pending") == "pending"][:limit]

        if not pending:
            return "No pending jobs found. All jobs in jobs.json are already processed."

        lines = []
        for index, job in enumerate(pending, start=1):
            lines.append(
                f"{index}. {job.get('company', 'Unknown')} — {job.get('role', 'Unknown role')}\n"
                f"   URL: {job.get('url', 'N/A')}\n"
                f"   Description: {job.get('description', 'N/A')[:500]}"
            )
        return "\n\n".join(lines)


class MarkJobProcessedInput(BaseModel):
    company: str = Field(..., description="Company name to mark as processed")
    role: str = Field(..., description="Role title to mark as processed")


class MarkJobProcessedTool(BaseTool):
    name: str = "mark_job_processed"
    description: str = (
        "Mark a job as processed in jobs.json after the application package is saved."
    )
    args_schema: Type[BaseModel] = MarkJobProcessedInput

    def _run(self, company: str, role: str) -> str:
        if not JOBS_FILE.exists():
            return "jobs.json not found — nothing to update."

        jobs = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
        updated = False
        for job in jobs:
            if (
                job.get("company", "").lower() == company.lower()
                and job.get("role", "").lower() == role.lower()
            ):
                job["status"] = "processed"
                job["processed_at"] = datetime.now(timezone.utc).isoformat()
                updated = True
                break

        if not updated:
            return f"No matching pending job found for {company} — {role}."

        JOBS_FILE.write_text(json.dumps(jobs, indent=2), encoding="utf-8")
        return f"Marked {company} — {role} as processed in jobs.json."
