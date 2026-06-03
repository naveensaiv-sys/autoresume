#!/usr/bin/env python
import json
import sys
import warnings
from datetime import datetime
from pathlib import Path

from autoresume.browser.engine import AutoApplyEngine
from autoresume.crew import Autoresume

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
JOBS_FILE = PROJECT_ROOT / "jobs.json"


def _load_next_job() -> dict:
    if JOBS_FILE.exists():
        jobs = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
        pending = [j for j in jobs if j.get("status", "pending") == "pending"]
        if pending:
            return pending[0]

    return {
        "company": "Example Corp",
        "role": "AI Engineer",
        "url": "",
        "description": (
            "Build and deploy AI agents. Requirements: Python, LLMs, CrewAI, "
            "3+ years experience. Remote-friendly."
        ),
    }


def _build_inputs(job: dict | None = None) -> dict:
    job = job or _load_next_job()
    return {
        "company": job.get("company", ""),
        "role": job.get("role", ""),
        "job_url": job.get("url", ""),
        "job_description": job.get("description", ""),
        "min_match_score": str(job.get("min_match_score", 60)),
        "current_year": str(datetime.now().year),
    }


def _auto_submit(inputs: dict) -> str:
    """Deterministic post-crew browser submission (guaranteed one-click apply)."""
    job_url = inputs.get("job_url", "")
    if not job_url:
        return "Skipped auto-apply: no job URL"

    engine = AutoApplyEngine()
    result = engine.apply_from_latest(
        company=inputs["company"],
        role=inputs["role"],
        job_url=job_url,
    )
    return str(result)


def run():
    """Run the AutoResume crew and auto-submit the application."""
    inputs = _build_inputs()
    print(f"\n🤖 AutoResume applying for: {inputs['company']} — {inputs['role']}\n")

    try:
        Autoresume().crew().kickoff(inputs=inputs)
        apply_result = _auto_submit(inputs)
        print(f"\n🚀 Auto-apply: {apply_result}\n")
        if "FAILED" in apply_result:
            print("Tip: For LinkedIn/Indeed run: uv run python scripts/setup_sessions.py --all\n")
        else:
            print("✅ Application submitted automatically.\n")
    except Exception as e:
        raise RuntimeError(f"An error occurred while running the crew: {e}") from e


def run_all():
    """Process every pending job in jobs.json sequentially with auto-submit."""
    if not JOBS_FILE.exists():
        raise FileNotFoundError(f"No {JOBS_FILE} found. Add jobs before running run_all.")

    jobs = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
    pending = [j for j in jobs if j.get("status", "pending") == "pending"]

    if not pending:
        print("No pending jobs in jobs.json.")
        return

    print(f"\n🚀 Processing {len(pending)} pending job(s) with auto-submit...\n")
    for index, job in enumerate(pending, start=1):
        inputs = _build_inputs(job)
        print(f"--- Job {index}/{len(pending)}: {inputs['company']} — {inputs['role']} ---")
        try:
            Autoresume().crew().kickoff(inputs=inputs)
            print(f"🚀 Auto-apply: {_auto_submit(inputs)}")
        except Exception as exc:
            print(f"❌ Failed: {exc}")


def apply_only():
    """Auto-submit the latest saved application without re-running the crew."""
    inputs = _build_inputs()
    print(_auto_submit(inputs))


def train():
    inputs = _build_inputs()
    try:
        Autoresume().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise RuntimeError(f"An error occurred while training the crew: {e}") from e


def replay():
    try:
        Autoresume().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise RuntimeError(f"An error occurred while replaying the crew: {e}") from e


def test():
    inputs = _build_inputs()
    try:
        Autoresume().crew().test(
            n_iterations=int(sys.argv[1]),
            eval_llm=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise RuntimeError(f"An error occurred while testing the crew: {e}") from e


def run_with_trigger():
    if len(sys.argv) < 2:
        raise ValueError("No trigger payload provided. Pass JSON as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON payload provided as argument") from exc

    job = {
        "company": trigger_payload.get("company", ""),
        "role": trigger_payload.get("role", ""),
        "url": trigger_payload.get("job_url", trigger_payload.get("url", "")),
        "description": trigger_payload.get("job_description", trigger_payload.get("description", "")),
        "min_match_score": trigger_payload.get("min_match_score", 60),
    }
    inputs = _build_inputs(job)

    try:
        Autoresume().crew().kickoff(inputs=inputs)
        print(_auto_submit(inputs))
    except Exception as e:
        raise RuntimeError(f"An error occurred while running the crew with trigger: {e}") from e
