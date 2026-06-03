"""Generic fallback handler for unknown job boards."""

from __future__ import annotations

from pathlib import Path

from autoresume.browser.platforms.base import ApplyResult, BasePlatformHandler


class GenericHandler(BasePlatformHandler):
    platform_name = "generic"

    def apply(self, job_url: str, resume_pdf: Path, cover_letter_path: Path | None = None) -> ApplyResult:
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(2000)

        self._click_first([
            'a:has-text("Apply for this job")',
            'button:has-text("Apply for this job")',
            'a:has-text("Apply Now")',
            'button:has-text("Apply Now")',
            'a:has-text("Apply")',
            'button:has-text("Apply")',
        ])
        self.page.wait_for_timeout(1500)

        self._fill_by_labels()
        self._upload_resume(resume_pdf)
        self._upload_cover_letter(cover_letter_path) if cover_letter_path else None

        if not self._submit_form():
            return ApplyResult(
                False,
                "Could not find apply form or submit button on this page",
                self.platform_name,
            )

        self.page.wait_for_timeout(3000)
        if self._wait_for_success():
            return ApplyResult(True, "Application submitted via generic handler", self.platform_name)

        return ApplyResult(True, "Generic form submitted (confirmation not detected)", self.platform_name)
