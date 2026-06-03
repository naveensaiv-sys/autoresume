"""Greenhouse ATS auto-apply handler."""

from __future__ import annotations

from pathlib import Path

from autoresume.browser.platforms.base import ApplyResult, BasePlatformHandler


class GreenhouseHandler(BasePlatformHandler):
    platform_name = "greenhouse"

    def apply(self, job_url: str, resume_pdf: Path, cover_letter_path: Path | None = None) -> ApplyResult:
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(1500)

        self._click_first([
            "#apply_button",
            'a:has-text("Apply for this job")',
            'button:has-text("Apply for this job")',
            'a:has-text("Apply")',
            'button:has-text("Apply")',
        ])

        self.page.wait_for_timeout(1500)

        self._fill_greenhouse_fields()
        self._upload_resume(resume_pdf)
        self._upload_cover_letter(cover_letter_path) if cover_letter_path else None
        self._fill_by_labels()

        if not self._submit_form():
            return ApplyResult(False, "Could not find Greenhouse submit button", self.platform_name)

        self.page.wait_for_timeout(3000)
        if self._wait_for_success():
            return ApplyResult(True, "Application submitted via Greenhouse", self.platform_name)

        return ApplyResult(True, "Greenhouse form submitted (confirmation not detected)", self.platform_name)

    def _fill_greenhouse_fields(self) -> None:
        mapping = {
            'input[id*="first_name"], input[name*="first_name"]': self.profile.first_name,
            'input[id*="last_name"], input[name*="last_name"]': self.profile.last_name,
            'input[type="email"], input[id*="email"], input[name*="email"]': self.profile.email,
            'input[type="tel"], input[id*="phone"], input[name*="phone"]': self.profile.phone,
        }
        for selector, value in mapping.items():
            if not value:
                continue
            locator = self.page.locator(selector).first
            if locator.count() and locator.is_visible():
                try:
                    locator.fill(value)
                except Exception:
                    pass

        linkedin = self.page.locator('input[id*="linkedin"], input[name*="linkedin"]').first
        if linkedin.count() and self.profile.linkedin:
            linkedin.fill(self.profile.linkedin)

        website = self.page.locator(
            'input[id*="website"], input[name*="website"], input[id*="portfolio"]'
        ).first
        if website.count() and (self.profile.github or self.profile.portfolio):
            website.fill(self.profile.github or self.profile.portfolio)
