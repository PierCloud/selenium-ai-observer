from fastapi import FastAPI, HTTPException

from app.browser_agent import BrowserAgentService
from app.config import load_settings
from app.diagnostics import DeterministicDiagnosticService
from app.exploratory import ExploratoryTaskBuilder
from app.llm import DiagnosticLlmService
from app.schemas import (
    AgentRunRequest,
    AgentRunResponse,
    DiagnosticRequest,
    DiagnosticResponse,
    HealthResponse,
    ExploratoryRunRequest,
    TestObservationRequest,
    TestObservationResponse,
)
from app.storage import ObservationStore


def create_app() -> FastAPI:
    settings = load_settings()
    store = ObservationStore(settings.runs_dir)
    diagnostics = DeterministicDiagnosticService()
    llm_diagnostics = DiagnosticLlmService(settings)
    browser_agent = BrowserAgentService(settings)
    exploratory_builder = ExploratoryTaskBuilder(settings)

    app = FastAPI(title=settings.app_name, version=settings.app_version)

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            app=settings.app_name,
            version=settings.app_version,
            agent_ready=settings.agent_ready,
            llm_provider=settings.llm_provider,
            local_llm_ready=settings.local_llm_ready,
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

    @app.post("/observe/diagnose-ai", response_model=DiagnosticResponse)
    def diagnose_observation_with_llm(request: DiagnosticRequest) -> DiagnosticResponse:
        return llm_diagnostics.diagnose(request.observation)

    async def execute_exploratory_case(request: ExploratoryRunRequest) -> AgentRunResponse:
        agent_request = exploratory_builder.build_agent_request(request)
        try:
            return await browser_agent.run(agent_request)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"Exploratory execution failed: {exc}") from exc

    @app.post("/exploratory/run", response_model=AgentRunResponse)
    async def run_exploratory_case(request: ExploratoryRunRequest) -> AgentRunResponse:
        return await execute_exploratory_case(request)

    @app.post("/ragger/exploratory/run", response_model=AgentRunResponse)
    async def run_ragger_exploratory_case(request: ExploratoryRunRequest) -> AgentRunResponse:
        return await execute_exploratory_case(request)

    return app
