"""Base class for job board application handlers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

from autoresume.browser.profile import ApplicantProfile, answer_for_question


class ApplyResult:
    def __init__(self, success: bool, message: str, platform: str, screenshot: Path | None = None):
        self.success = success
        self.message = message
        self.platform = platform
        self.screenshot = screenshot

    def __str__(self) -> str:
        status = "SUBMITTED" if self.success else "FAILED"
        return f"[{status}] {self.platform}: {self.message}"


class BasePlatformHandler(ABC):
    platform_name = "generic"

    def __init__(self, page: Page, profile: ApplicantProfile, headless: bool = True):
        self.page = page
        self.profile = profile
        self.headless = headless

    @abstractmethod
    def apply(
        self,
        job_url: str,
        resume_pdf: Path,
        cover_letter_path: Path | None = None,
    ) -> ApplyResult:
        raise NotImplementedError

    def _click_first(self, selectors: list[str], timeout: int = 8000) -> bool:
        for selector in selectors:
            try:
                locator = self.page.locator(selector).first
                if locator.count() and locator.is_visible(timeout=2000):
                    locator.click(timeout=timeout)
                    return True
            except PlaywrightTimeout:
                continue
            except Exception:
                continue
        return False

    def _fill_by_labels(self) -> None:
        """Fill common fields by matching label text."""
        fields = self.page.locator("input, textarea, select").all()
        for field in fields:
            try:
                if not field.is_visible():
                    continue
                tag = field.evaluate("el => el.tagName.toLowerCase()")
                field_type = (field.get_attribute("type") or "").lower()
                if field_type in ("hidden", "submit", "button", "checkbox", "radio", "file"):
                    continue

                label_text = self._label_for(field)
                if not label_text:
                    continue

                value = answer_for_question(self.profile, label_text)
                if not value:
                    continue

                if tag == "select":
                    self._fill_select(field, value)
                else:
                    current = field.input_value(timeout=1000) if field_type not in ("file",) else ""
                    if not current:
                        field.fill(value)
            except Exception:
                continue

    def _label_for(self, field) -> str:
        field_id = field.get_attribute("id") or ""
        name = field.get_attribute("name") or ""
        placeholder = field.get_attribute("placeholder") or ""
        aria = field.get_attribute("aria-label") or ""

        if field_id:
            label = self.page.locator(f'label[for="{field_id}"]').first
            if label.count():
                return label.inner_text(timeout=500).strip()

        parent_label = field.locator("xpath=ancestor::label[1]")
        if parent_label.count():
            return parent_label.inner_text(timeout=500).strip()

        return " ".join(filter(None, [aria, placeholder, name, field_id])).strip()

    def _fill_select(self, field, value: str) -> None:
        try:
            field.select_option(label=value)
        except Exception:
            try:
                field.select_option(value=value)
            except Exception:
                options = field.locator("option").all()
                for option in options:
                    text = option.inner_text().strip().lower()
                    if value.lower() in text or text in ("yes", "no"):
                        if "sponsor" in value.lower() or "visa" in value.lower():
                            target = "no" if value.lower().startswith("n") else "yes"
                            if text == target:
                                option.click()
                                return
                        option.click()
                        return

    def _upload_resume(self, resume_pdf: Path) -> None:
        upload_selectors = [
            'input[type="file"]',
            'input[accept*="pdf"]',
            'input[name*="resume"]',
            'input[id*="resume"]',
        ]
        for selector in upload_selectors:
            locator = self.page.locator(selector).first
            if locator.count():
                locator.set_input_files(str(resume_pdf))
                return

    def _upload_cover_letter(self, cover_letter_path: Path) -> None:
        if not cover_letter_path or not cover_letter_path.exists():
            return
        selectors = [
            'input[type="file"][name*="cover"]',
            'input[type="file"][id*="cover"]',
            'textarea[name*="cover"]',
            'textarea[id*="cover"]',
        ]
        for selector in selectors:
            locator = self.page.locator(selector).first
            if not locator.count() or not locator.is_visible():
                continue
            tag = locator.evaluate("el => el.tagName.toLowerCase()")
            if tag == "textarea":
                locator.fill(cover_letter_path.read_text(encoding="utf-8"))
                return
            locator.set_input_files(str(cover_letter_path))
            return

    def _submit_form(self) -> bool:
        submit_selectors = [
            'button[type="submit"]',
            'input[type="submit"]',
            'button:has-text("Submit application")',
            'button:has-text("Submit Application")',
            'button:has-text("Submit")',
            'button:has-text("Apply")',
            'button:has-text("Send application")',
            '[data-test="submit-application"]',
        ]
        return self._click_first(submit_selectors)

    def _wait_for_success(self) -> bool:
        success_patterns = [
            "application submitted",
            "thank you for applying",
            "thanks for applying",
            "application received",
            "successfully submitted",
            "your application has been",
        ]
        self.page.wait_for_timeout(2000)
        body = self.page.inner_text("body").lower()
        return any(pattern in body for pattern in success_patterns)
