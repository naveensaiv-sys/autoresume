"""LinkedIn Easy Apply handler."""

from __future__ import annotations

from pathlib import Path

from autoresume.browser.platforms.base import ApplyResult, BasePlatformHandler


class LinkedInHandler(BasePlatformHandler):
    platform_name = "linkedin"
    max_steps = 12

    def apply(self, job_url: str, resume_pdf: Path, cover_letter_path: Path | None = None) -> ApplyResult:
        self.page.goto(job_url, wait_until="domcontentloaded", timeout=60000)
        self.page.wait_for_timeout(2500)

        if "authwall" in self.page.url or "login" in self.page.url:
            return ApplyResult(
                False,
                "LinkedIn session expired. Run: uv run python scripts/setup_sessions.py --linkedin",
                self.platform_name,
            )

        if not self._click_first([
            'button.jobs-apply-button',
            'button:has-text("Easy Apply")',
            'button[aria-label*="Easy Apply"]',
        ]):
            return ApplyResult(False, "Easy Apply button not found on LinkedIn job", self.platform_name)

        self.page.wait_for_timeout(1500)

        for _ in range(self.max_steps):
            self._fill_visible_modal_fields(resume_pdf, cover_letter_path)
            if self._click_first([
                'button[aria-label="Submit application"]',
                'button:has-text("Submit application")',
            ]):
                self.page.wait_for_timeout(3000)
                if self._wait_for_success() or self.page.locator('button[aria-label="Dismiss"]').count():
                    return ApplyResult(True, "Application submitted via LinkedIn Easy Apply", self.platform_name)
                return ApplyResult(True, "LinkedIn submit clicked (confirmation not detected)", self.platform_name)

            if not self._click_first([
                'button[aria-label="Continue to next step"]',
                'button[aria-label="Review your application"]',
                'button:has-text("Next")',
                'button:has-text("Review")',
            ]):
                break
            self.page.wait_for_timeout(1200)

        return ApplyResult(False, "LinkedIn Easy Apply flow did not complete", self.platform_name)

    def _fill_visible_modal_fields(self, resume_pdf: Path, cover_letter_path: Path | None) -> None:
        modal = self.page.locator('.jobs-easy-apply-modal, [role="dialog"]').first
        scope = modal if modal.count() else self.page

        inputs = scope.locator("input, textarea, select").all()
        for field in inputs:
            try:
                if not field.is_visible():
                    continue
                field_type = (field.get_attribute("type") or "").lower()
                if field_type in ("hidden", "submit", "button", "checkbox", "radio"):
                    continue
                if field_type == "file":
                    field.set_input_files(str(resume_pdf))
                    continue
                label = self._label_for(field)
                if not label:
                    continue
                from autoresume.browser.profile import answer_for_question
                value = answer_for_question(self.profile, label)
                if value and not field.input_value():
                    field.fill(value)
            except Exception:
                continue

        if cover_letter_path and cover_letter_path.exists():
            textarea = scope.locator('textarea').first
            if textarea.count() and textarea.is_visible() and not textarea.input_value():
                textarea.fill(cover_letter_path.read_text(encoding="utf-8")[:2000])
