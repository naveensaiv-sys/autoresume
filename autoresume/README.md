# AutoResume — One-Click Job Application Bot

CrewAI + Playwright autobot that analyzes jobs, tailors your resume, writes cover letters, and **automatically submits applications** — zero manual steps.

## How it works

```
jobs.json → Analyze → Tailor Resume → Cover Letter → Package → 🚀 Auto-Submit (Playwright)
```

Supported platforms:
- **Greenhouse** (boards.greenhouse.io)
- **Lever** (jobs.lever.co)
- **Ashby** (jobs.ashbyhq.com)
- **LinkedIn** Easy Apply (session required)
- **Indeed** (session required)
- **Generic** fallback for other career pages

## Quick start

### 1. Install

```bash
cd autoresume
uv sync
uv run playwright install chromium
```

### 2. Configure

```bash
cp .env.example .env
```

Edit `.env` with your `OPENAI_API_KEY` and applicant details (name, email, phone, etc.).

Edit `knowledge/resume.txt` with your real resume.

### 3. One-time login (LinkedIn / Indeed only)

```bash
uv run python scripts/setup_sessions.py --all
```

A browser opens — log in, then press Enter. Sessions are saved to `browser_sessions/` and reused automatically.

Greenhouse, Lever, and Ashby do **not** require login.

### 4. Add jobs

Edit `jobs.json`:

```json
[
  {
    "company": "Stripe",
    "role": "ML Engineer",
    "url": "https://boards.greenhouse.io/stripe/jobs/123",
    "description": "Full job description (fallback if scrape fails)",
    "status": "pending"
  }
]
```

### 5. One-click apply

```bash
crewai run        # next pending job — fully automated
uv run run_all    # all pending jobs
```

That's it. The bot will:
1. Analyze the job and score fit
2. Tailor your resume + write cover letter
3. Open the job URL in a headless browser
4. Fill the form, upload resume PDF, click Submit
5. Save a screenshot + update tracker

## Output

```
output/applications/{company}_{role}_{timestamp}/
├── job_analysis.md
├── tailored_resume.md
├── tailored_resume.pdf      ← uploaded automatically
├── cover_letter.md
├── application_answers.md
├── submit_screenshot.png    ← proof of submission
└── metadata.json
```

## Commands

| Command | Description |
|---|---|
| `crewai run` | Process next job + auto-submit |
| `uv run run_all` | Process all pending jobs |
| `uv run apply_only` | Re-submit latest saved application |
| `uv run python scripts/setup_sessions.py --linkedin` | Save LinkedIn session |

## Environment variables

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Yes | LLM for tailoring |
| `APPLICANT_EMAIL` | Yes | Auto-filled in forms |
| `APPLICANT_PHONE` | Yes | Auto-filled in forms |
| `APPLICANT_FIRST_NAME` | Yes | Auto-filled |
| `APPLICANT_LAST_NAME` | Yes | Auto-filled |
| `AUTO_APPLY_HEADLESS` | No | `true` (default) or `false` to watch browser |

## Troubleshooting

| Issue | Fix |
|---|---|
| LinkedIn/Indeed "session expired" | Re-run `setup_sessions.py` |
| Submit button not found | Job may use Workday or custom ATS — add URL to a supported platform |
| CAPTCHA appears | Set `AUTO_APPLY_HEADLESS=false`, complete CAPTCHA once, re-run |
| Low fit score | Adjust `min_match_score` in jobs.json |

## Architecture

- **CrewAI agents** — content generation (analysis, resume, cover letter)
- **Playwright engine** — deterministic browser submission (not LLM-driven)
- **Platform handlers** — specialized logic per ATS
- **Session persistence** — LinkedIn/Indeed cookies saved locally
