"""Indeed auto-apply handler."""

from __future__ import annotations

from pathlib import Path

from autoresume.browser.platforms.base import ApplyResult, BasePlatformHandler


class IndeedHandler(BasePlatformHandler):
    platform_name = "indeed"

    def apply(self, job_url: str, resume_pdf: Path, cover_letter_path: Path | None = None) -> ApplyResult:
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(2500)

        if "secure.indeed.com" in self.page.url or "login" in self.page.url:
            return ApplyResult(
                False,
                "Indeed session expired. Run: uv run python scripts/setup_sessions.py --indeed",
                self.platform_name,
            )

        if not self._click_first([
            'button:has-text("Apply now")',
            'a:has-text("Apply now")',
            'button:has-text("Apply on company site")',
            'button:has-text("Apply")',
        ]):
            return ApplyResult(False, "Apply button not found on Indeed", self.platform_name)

        self.page.wait_for_timeout(2000)

        # Indeed sometimes opens a new tab for external apply
        if len(self.page.context.pages) > 1:
            self.page = self.page.context.pages[-1]
            self.page.wait_for_load_state("domcontentloaded")

        self._fill_by_labels()
        self._upload_resume(resume_pdf)
        self._upload_cover_letter(cover_letter_path) if cover_letter_path else None

        for _ in range(8):
            if self._submit_form():
                self.page.wait_for_timeout(3000)
                if self._wait_for_success():
                    return ApplyResult(True, "Application submitted via Indeed", self.platform_name)
                return ApplyResult(True, "Indeed submit clicked (confirmation not detected)", self.platform_name)
            if not self._click_first(['button:has-text("Continue")', 'button:has-text("Next")']):
                break
            self.page.wait_for_timeout(1200)

        return ApplyResult(False, "Indeed apply flow did not complete", self.platform_name)
