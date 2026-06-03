"""One-click job application browser engine."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

from autoresume.browser.platforms import HANDLERS, detect_platform
from autoresume.browser.platforms.base import ApplyResult
from autoresume.browser.profile import ApplicantProfile, load_profile
from autoresume.browser.resume_pdf import write_pdf_from_markdown

PROJECT_ROOT = Path(__file__).resolve().parents[3]
OUTPUT_DIR = PROJECT_ROOT / "output" / "applications"
SESSIONS_DIR = PROJECT_ROOT / "browser_sessions"
TRACKER_FILE = PROJECT_ROOT / "output" / "application_tracker.json"


class AutoApplyEngine:
    def __init__(self, headless: bool | None = None):
        load_dotenv(PROJECT_ROOT / ".env")
        if headless is None:
            headless = os.getenv("AUTO_APPLY_HEADLESS", "true").lower() != "false"
        self.headless = headless
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

    def apply_from_folder(self, app_folder: Path, job_url: str) -> ApplyResult:
        resume_md = (app_folder / "tailored_resume.md").read_text(encoding="utf-8")
        cover_md = (app_folder / "cover_letter.md").read_text(encoding="utf-8")
        answers_md = ""
        if (app_folder / "application_answers.md").exists():
            answers_md = (app_folder / "application_answers.md").read_text(encoding="utf-8")

        profile = load_profile(
            cover_letter=cover_md,
            application_answers=answers_md,
            resume_text=resume_md,
        )
        return self.apply(
            job_url=job_url,
            profile=profile,
            resume_markdown=resume_md,
            cover_letter_markdown=cover_md,
            app_folder=app_folder,
        )

    def apply_from_latest(self, company: str, role: str, job_url: str) -> ApplyResult:
        folder = self._find_latest_folder(company, role)
        if not folder:
            return ApplyResult(False, f"No application folder found for {company} — {role}", "none")
        return self.apply_from_folder(folder, job_url)

    def apply(
        self,
        job_url: str,
        profile: ApplicantProfile,
        resume_markdown: str,
        cover_letter_markdown: str,
        app_folder: Path | None = None,
    ) -> ApplyResult:
        if not job_url:
            return ApplyResult(False, "No job URL provided — cannot auto-apply", "none")

        folder = app_folder or (OUTPUT_DIR / "temp_apply")
        folder.mkdir(parents=True, exist_ok=True)

        resume_pdf = folder / "tailored_resume.pdf"
        cover_letter_txt = folder / "cover_letter.txt"
        write_pdf_from_markdown(resume_markdown, resume_pdf)
        cover_letter_txt.write_text(cover_letter_markdown, encoding="utf-8")

        platform = detect_platform(job_url)
        screenshot_path = folder / "submit_screenshot.png"

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=self.headless)
            context = self._create_context(browser, platform)
            page = context.new_page()

            try:
                handler_cls = HANDLERS.get(platform, HANDLERS["generic"])
                handler = handler_cls(page, profile, headless=self.headless)
                result = handler.apply(job_url, resume_pdf, cover_letter_txt)
                page.screenshot(path=str(screenshot_path), full_page=True)
                result.screenshot = screenshot_path
            except Exception as exc:
                page.screenshot(path=str(screenshot_path), full_page=True)
                result = ApplyResult(False, f"Browser error: {exc}", platform, screenshot_path)
            finally:
                context.close()
                browser.close()

        self._update_tracker(job_url, result, folder)
        self._update_metadata(folder, result)
        return result

    def _create_context(self, browser, platform: str):
        storage_path = SESSIONS_DIR / f"{platform}.json"
        if platform in ("linkedin", "indeed") and storage_path.exists():
            return browser.new_context(storage_state=str(storage_path))
        return browser.new_context(
            viewport={"width": 1440, "height": 900},
            user_agent=(
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            ),
        )

    def _find_latest_folder(self, company: str, role: str) -> Path | None:
        if not OUTPUT_DIR.exists():
            return None
        company_slug = company.lower().replace(" ", "_")
        role_slug = role.lower().replace(" ", "_")
        matches = sorted(
            [
                path
                for path in OUTPUT_DIR.iterdir()
                if path.is_dir()
                and company_slug in path.name.lower()
                and role_slug in path.name.lower()
            ],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        return matches[0] if matches else None

    def _update_metadata(self, folder: Path | None, result: ApplyResult) -> None:
        if not folder:
            return
        meta_path = folder / "metadata.json"
        metadata = {}
        if meta_path.exists():
            metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        metadata["auto_apply"] = {
            "success": result.success,
            "platform": result.platform,
            "message": result.message,
            "submitted_at": datetime.now(timezone.utc).isoformat(),
            "screenshot": str(result.screenshot) if result.screenshot else None,
        }
        metadata["status"] = "submitted" if result.success else "submit_failed"
        meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    def _update_tracker(self, job_url: str, result: ApplyResult, folder: Path | None) -> None:
        if not TRACKER_FILE.exists():
            return
        tracker = json.loads(TRACKER_FILE.read_text(encoding="utf-8"))
        folder_key = str(folder.relative_to(PROJECT_ROOT)) if folder else ""
        for app in reversed(tracker.get("applications", [])):
            if app.get("folder") == folder_key or app.get("job_url") == job_url:
                app["status"] = "submitted" if result.success else "submit_failed"
                app["auto_apply_message"] = result.message
                app["auto_apply_platform"] = result.platform
                break
        TRACKER_FILE.write_text(json.dumps(tracker, indent=2), encoding="utf-8")
