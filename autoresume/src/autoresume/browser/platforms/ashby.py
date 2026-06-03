"""Ashby ATS auto-apply handler."""

from __future__ import annotations

from pathlib import Path

from autoresume.browser.platforms.base import ApplyResult, BasePlatformHandler


class AshbyHandler(BasePlatformHandler):
    platform_name = "ashby"

    def apply(self, job_url: str, resume_pdf: Path, cover_letter_path: Path | None = None) -> ApplyResult:
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(1500)

        self._click_first([
            'button:has-text("Apply")',
            'a:has-text("Apply")',
        ])
        self.page.wait_for_timeout(1500)

        self._fill_by_labels()
        self._upload_resume(resume_pdf)
        self._upload_cover_letter(cover_letter_path) if cover_letter_path else None

        if not self._submit_form():
            return ApplyResult(False, "Could not find Ashby submit button", self.platform_name)

        self.page.wait_for_timeout(3000)
        if self._wait_for_success():
            return ApplyResult(True, "Application submitted via Ashby", self.platform_name)

        return ApplyResult(True, "Ashby form submitted (confirmation not detected)", self.platform_name)
