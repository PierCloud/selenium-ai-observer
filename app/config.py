import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ObserverSettings:
    app_name: str
    app_version: str
    runs_dir: Path
    default_model: str
    default_headless: bool
    default_allowed_domains: list[str]
    browser_use_api_key_present: bool
    openai_api_key_present: bool

    @property
    def agent_ready(self) -> bool:
        return self.browser_use_api_key_present or self.openai_api_key_present


def load_settings() -> ObserverSettings:
    return ObserverSettings(
        app_name="selenium-ai-observer",
        app_version="0.2.0",
        runs_dir=Path(os.getenv("AI_OBSERVER_RUNS_DIR", "runs")),
        default_model=os.getenv("AI_OBSERVER_MODEL", "browser-use/bu-30b-a3b-preview"),
        default_headless=os.getenv("AI_OBSERVER_HEADLESS", "true").lower() == "true",
        default_allowed_domains=parse_allowed_domains(os.getenv("AI_OBSERVER_ALLOWED_DOMAINS", "*")),
        browser_use_api_key_present=bool(os.getenv("BROWSER_USE_API_KEY")),
        openai_api_key_present=bool(os.getenv("OPENAI_API_KEY")),
    )


def parse_allowed_domains(raw_value: str) -> list[str]:
    domains = [item.strip() for item in raw_value.split(",") if item.strip()]
    return domains or ["*"]
