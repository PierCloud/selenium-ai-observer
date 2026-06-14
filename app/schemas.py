from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    app: str
    version: str
    agent_ready: bool
    llm_provider: str
    local_llm_ready: bool
    runs_dir: str


class AgentRunRequest(BaseModel):
    task: str = Field(min_length=1)
    model: str | None = None
    headless: bool | None = None
    allowed_domains: list[str] | None = None
    max_steps: int = Field(default=20, ge=1, le=100)
    dry_run: bool = False


class AgentRunResponse(BaseModel):
    status: str
    final_result: str | None
    history: Any | None = None
    provider: str


class TestObservationRequest(BaseModel):
    test_name: str = Field(min_length=1)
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


class DiagnosticRequest(BaseModel):
    observation: TestObservationRequest


class DiagnosticResponse(BaseModel):
    status: str
    summary: str
    probable_causes: list[str]
    recommended_actions: list[str]
    severity: str
    provider: str = "deterministic"


class ExploratoryRunRequest(BaseModel):
    case_id: str | None = None
    title: str | None = None
    natural_language_test: str = Field(min_length=1)
    base_url: str | None = None
    credentials_hint: str | None = None
    acceptance_criteria: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    dry_run: bool = True
    max_steps: int = Field(default=25, ge=1, le=100)
    allowed_domains: list[str] | None = None
