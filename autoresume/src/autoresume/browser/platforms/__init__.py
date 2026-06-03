"""Platform handler registry."""

from autoresume.browser.platforms.ashby import AshbyHandler
from autoresume.browser.platforms.generic import GenericHandler
from autoresume.browser.platforms.greenhouse import GreenhouseHandler
from autoresume.browser.platforms.indeed import IndeedHandler
from autoresume.browser.platforms.lever import LeverHandler
from autoresume.browser.platforms.linkedin import LinkedInHandler

HANDLERS = {
    "greenhouse": GreenhouseHandler,
    "lever": LeverHandler,
    "ashby": AshbyHandler,
    "linkedin": LinkedInHandler,
    "indeed": IndeedHandler,
    "generic": GenericHandler,
}


def detect_platform(job_url: str) -> str:
    url = job_url.lower()
    if any(token in url for token in ("greenhouse.io", "grnh.se")):
        return "greenhouse"
    if "lever.co" in url:
        return "lever"
    if "ashbyhq.com" in url:
        return "ashby"
    if "linkedin.com" in url:
        return "linkedin"
    if "indeed.com" in url:
        return "indeed"
    return "generic"
