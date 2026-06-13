from fastapi import FastAPI, HTTPException

from app.browser_agent import BrowserAgentService
from app.config import load_settings
from app.diagnostics import DeterministicDiagnosticService
from app.schemas import (
    AgentRunRequest,
    AgentRunResponse,
    DiagnosticRequest,
    DiagnosticResponse,
    HealthResponse,
    TestObservationRequest,
    TestObservationResponse,
)
from app.storage import ObservationStore


def create_app() -> FastAPI:
    settings = load_settings()
    store = ObservationStore(settings.runs_dir)
    diagnostics = DeterministicDiagnosticService()
    browser_agent = BrowserAgentService(settings)

    app = FastAPI(title=settings.app_name, version=settings.app_version)

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app=settings.app_name,
            version=settings.app_version,
            agent_ready=settings.agent_ready,
            runs_dir=str(settings.runs_dir),
        )

    @app.post("/agent/run", response_model=AgentRunResponse)
    async def run_browser_agent(request: AgentRunRequest) -> AgentRunResponse:
        try:
            return await browser_agent.run(request)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Agent execution failed: {exc}") from exc

    @app.post("/observe/test-event", response_model=TestObservationResponse)
    def store_test_observation(request: TestObservationRequest) -> TestObservationResponse:
        run_id, artifact_path = store.save(request.test_name, request.model_dump())
        return TestObservationResponse(
            status="stored",
            run_id=run_id,
            artifact_path=str(artifact_path),
        )

    @app.post("/observe/diagnose", response_model=DiagnosticResponse)
    def diagnose_observation(request: DiagnosticRequest) -> DiagnosticResponse:
        return diagnostics.diagnose(request.observation)

    return app
