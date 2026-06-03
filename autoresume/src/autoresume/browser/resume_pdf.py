"""Convert markdown resume/cover letter to PDF for upload."""

from __future__ import annotations

import html
import re
from pathlib import Path


def markdown_to_html(markdown_text: str) -> str:
    lines = markdown_text.splitlines()
    body: list[str] = []
    in_list = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append("<br/>")
            continue

        if stripped.startswith("# "):
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<h1>{html.escape(stripped[2:])}</h1>")
        elif stripped.startswith("## "):
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<h2>{html.escape(stripped[3:])}</h2>")
        elif stripped.startswith("### "):
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<h3>{html.escape(stripped[4:])}</h3>")
        elif stripped.startswith("- ") or stripped.startswith("* "):
            if not in_list:
                body.append("<ul>")
                in_list = True
            body.append(f"<li>{html.escape(stripped[2:])}</li>")
        else:
            if in_list:
                body.append("</ul>")
                in_list = False
            body.append(f"<p>{html.escape(stripped)}</p>")

    if in_list:
        body.append("</ul>")

    return f"""
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8"/>
  <style>
    body {{ font-family: Helvetica, Arial, sans-serif; font-size: 11pt; line-height: 1.4; margin: 36px; color: #111; }}
    h1 {{ font-size: 20pt; margin-bottom: 4px; }}
    h2 {{ font-size: 13pt; margin-top: 16px; margin-bottom: 4px; border-bottom: 1px solid #ccc; }}
    h3 {{ font-size: 11pt; margin-top: 10px; }}
    ul {{ margin-top: 4px; padding-left: 18px; }}
    p {{ margin: 4px 0; }}
  </style>
</head>
<body>
{''.join(body)}
</body>
</html>
"""


def write_pdf_from_markdown(markdown_text: str, output_path: Path) -> Path:
    from playwright.sync_api import sync_playwright

    output_path.parent.mkdir(parents=True, exist_ok=True)
    html_content = markdown_to_html(markdown_text)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_content(html_content, wait_until="networkidle")
        page.pdf(
            path=str(output_path),
            format="Letter",
            margin={"top": "0.5in", "bottom": "0.5in", "left": "0.6in", "right": "0.6in"},
            print_background=True,
        )
        browser.close()

    return output_path


def plain_text_from_markdown(markdown_text: str) -> str:
    text = re.sub(r"^#+\s*", "", markdown_text, flags=re.MULTILINE)
    text = re.sub(r"^[-*]\s*", "• ", text, flags=re.MULTILINE)
    return text.strip()
