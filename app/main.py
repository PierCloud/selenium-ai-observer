import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


RUNS_DIR = Path(os.getenv("AI_OBSERVER_RUNS_DIR", "runs"))
DEFAULT_MODEL = os.getenv("AI_OBSERVER_MODEL", "browser-use/bu-30b-a3b-preview")
DEFAULT_HEADLESS = os.getenv("AI_OBSERVER_HEADLESS", "true").lower() == "true"
DEFAULT_ALLOWED_DOMAINS = [
    item.strip()
    for item in os.getenv("AI_OBSERVER_ALLOWED_DOMAINS", "*").split(",")
    if item.strip()
]

app = FastAPI(title="selenium-ai-observer", version="0.1.0")


class AgentRunRequest(BaseModel):
    task: str = Field(min_length=1)
    model: str | None = None
    headless: bool | None = None
    allowed_domains: list[str] | None = None
    max_steps: int = Field(default=20, ge=1, le=100)


class AgentRunResponse(BaseModel):
    status: str
    final_result: str | None
    history: Any | None = None


class TestObservationRequest(BaseModel):
    test_name: str
    step_name: str | None = None
    url: str | None = None
    page_title: str | None = None
    exception: str | None = None
    screenshot_base64: str | None = None
    dom_snapshot: str | None = None
    console_logs: list[str] = Field(default_factory=list)
    network_errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class TestObservationResponse(BaseModel):
    status: str
    run_id: str
    artifact_path: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/agent/run", response_model=AgentRunResponse)
async def run_browser_agent(request: AgentRunRequest) -> AgentRunResponse:
    try:
        from browser_use.beta import Agent, BrowserProfile
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Unable to load browser-use: {exc}") from exc

    allowed_domains = request.allowed_domains or DEFAULT_ALLOWED_DOMAINS
    headless = DEFAULT_HEADLESS if request.headless is None else request.headless
    model = request.model or DEFAULT_MODEL

    try:
        agent = Agent(
            task=request.task,
            llm=build_llm(model),
            browser_profile=BrowserProfile(
                headless=headless,
                allowed_domains=allowed_domains,
            ),
        )
        history = await agent.run(max_steps=request.max_steps)
        final_result = history.final_result() if hasattr(history, "final_result") else str(history)
        return AgentRunResponse(
            status="completed",
            final_result=final_result,
            history=str(history),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Agent execution failed: {exc}") from exc


@app.post("/observe/test-event", response_model=TestObservationResponse)
def store_test_observation(request: TestObservationRequest) -> TestObservationResponse:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    artifact_path = RUNS_DIR / f"{safe_name(request.test_name)}-{run_id}.json"

    payload = request.model_dump()
    payload["received_at"] = datetime.now(timezone.utc).isoformat()

    artifact_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    return TestObservationResponse(
        status="stored",
        run_id=run_id,
        artifact_path=str(artifact_path),
    )


def safe_name(value: str) -> str:
    cleaned = "".join(char if char.isalnum() or char in ("-", "_") else "-" for char in value)
    return cleaned.strip("-") or "test"


def build_llm(model: str) -> Any:
    if os.getenv("BROWSER_USE_API_KEY"):
        from browser_use.beta import ChatBrowserUse

        return ChatBrowserUse(model=model)

    if os.getenv("OPENAI_API_KEY"):
        from browser_use.beta import ChatOpenAI

        openai_model = model.removeprefix("openai/")
        return ChatOpenAI(model=openai_model)

    raise RuntimeError("Set BROWSER_USE_API_KEY or OPENAI_API_KEY before running /agent/run")
