from app.config import ObserverSettings
from app.schemas import AgentRunRequest, ExploratoryRunRequest


class ExploratoryTaskBuilder:
    def __init__(self, settings: ObserverSettings) -> None:
        self._settings = settings

    def build_agent_request(self, request: ExploratoryRunRequest) -> AgentRunRequest:
        base_url = request.base_url or self._settings.app_base_url
        task = self._build_task(request, base_url)
        return AgentRunRequest(
            task=task,
            headless=None,
            allowed_domains=request.allowed_domains,
            max_steps=request.max_steps,
            dry_run=request.dry_run,
        )

    def _build_task(self, request: ExploratoryRunRequest, base_url: str | None) -> str:
        parts = [
            "You are running an exploratory QA check from a natural-language test case.",
            "Do not perform destructive actions unless explicitly requested.",
            "Stop when the acceptance criteria can be evaluated or when blocked.",
        ]

        if request.case_id:
            parts.append(f"Case id: {request.case_id}")
        if request.title:
            parts.append(f"Title: {request.title}")
        if base_url:
            parts.append(f"Start from this application URL: {base_url}")
        if request.credentials_hint:
            parts.append(f"Credentials hint: {request.credentials_hint}")

        parts.append(f"Natural-language test case: {request.natural_language_test}")

        if request.acceptance_criteria:
            criteria = "\n".join(f"- {item}" for item in request.acceptance_criteria)
            parts.append(f"Acceptance criteria:\n{criteria}")

        parts.append(
            "Return what you did, what you observed, whether the flow appears pass/fail/blocked, "
            "and what a stable automated test should assert."
        )
        return "\n\n".join(parts)
