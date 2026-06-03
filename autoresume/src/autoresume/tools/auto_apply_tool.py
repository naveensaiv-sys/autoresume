"""CrewAI tool for one-click browser application submission."""

from __future__ import annotations

from pathlib import Path
from typing import Type

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from autoresume.browser.engine import AutoApplyEngine, PROJECT_ROOT, OUTPUT_DIR


class AutoApplyInput(BaseModel):
    company: str = Field(..., description="Company name")
    role: str = Field(..., description="Job title")
    job_url: str = Field(..., description="Job posting URL to submit application to")
    application_folder: str = Field(
        default="",
        description="Optional path to saved application folder relative to project root",
    )


class AutoApplyTool(BaseTool):
    name: str = "auto_apply"
    description: str = (
        "Automatically submit the job application via browser automation. "
        "Opens the job URL, fills the form, uploads resume PDF, and clicks submit. "
        "Use after save_application_pack. Requires job_url."
    )
    args_schema: Type[BaseModel] = AutoApplyInput

    def _run(
        self,
        company: str,
        role: str,
        job_url: str,
        application_folder: str = "",
    ) -> str:
        engine = AutoApplyEngine()

        if application_folder:
            folder = PROJECT_ROOT / application_folder
        else:
            folder = engine._find_latest_folder(company, role)
            if not folder:
                return f"No application folder found for {company} — {role}. Save package first."

        result = engine.apply_from_folder(folder, job_url)
        return str(result)
