"""Lever ATS auto-apply handler."""

from __future__ import annotations

from pathlib import Path

from autoresume.browser.platforms.base import ApplyResult, BasePlatformHandler


class LeverHandler(BasePlatformHandler):
    platform_name = "lever"

    def apply(self, job_url: str, resume_pdf: Path, cover_letter_path: Path | None = None) -> ApplyResult:
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(1500)

        self._click_first([
            'a.postings-btn',
            'a:has-text("Apply for this job")',
            'button:has-text("Apply for this job")',
            'a:has-text("Apply")',
        ])

        self.page.wait_for_timeout(1500)

        fields = {
            'input[name="name"]': self.profile.name,
            'input[name="email"]': self.profile.email,
            'input[name="phone"]': self.profile.phone,
            'input[name="org"]': self.profile.location,
            'input[name="urls[LinkedIn]"]': self.profile.linkedin,
            'input[name="urls[GitHub]"]': self.profile.github,
            'input[name="urls[Portfolio]"]': self.profile.portfolio,
        }
        for selector, value in fields.items():
            if not value:
                continue
            locator = self.page.locator(selector).first
            if locator.count():
                locator.fill(value)

        self._upload_resume(resume_pdf)

        if cover_letter_path and cover_letter_path.exists():
            comments = self.page.locator('textarea[name="comments"], textarea.additional-information')
            if comments.count():
                comments.first.fill(cover_letter_path.read_text(encoding="utf-8"))

        self._fill_by_labels()

        if not self._click_first(['button.template-btn-submit', 'button:has-text("Submit application")']):
            return ApplyResult(False, "Could not find Lever submit button", self.platform_name)

        self.page.wait_for_timeout(3000)
        if self._wait_for_success():
            return ApplyResult(True, "Application submitted via Lever", self.platform_name)

        return ApplyResult(True, "Lever form submitted (confirmation not detected)", self.platform_name)
