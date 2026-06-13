import os
from typing import Any

from app.config import ObserverSettings
from app.schemas import AgentRunRequest, AgentRunResponse


class BrowserAgentService:
    def __init__(self, settings: ObserverSettings) -> None:
        self._settings = settings

    async def run(self, request: AgentRunRequest) -> AgentRunResponse:
        if request.dry_run:
            return AgentRunResponse(
                status="dry-run",
                final_result=f"Agent would execute task: {request.task}",
                history={
                    "max_steps": request.max_steps,
                    "model": request.model or self._settings.default_model,
                    "headless": self._settings.default_headless if request.headless is None else request.headless,
                    "allowed_domains": request.allowed_domains or self._settings.default_allowed_domains,
                },
                provider="none",
            )

        try:
            from browser_use.beta import Agent, BrowserProfile
        except Exception as exc:
            raise RuntimeError(f"Unable to load browser-use: {exc}") from exc

        allowed_domains = request.allowed_domains or self._settings.default_allowed_domains
        headless = self._settings.default_headless if request.headless is None else request.headless
        model = request.model or self._settings.default_model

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
            provider=provider_name(),
        )


def build_llm(model: str) -> Any:
    if os.getenv("BROWSER_USE_API_KEY"):
        from browser_use.beta import ChatBrowserUse

        return ChatBrowserUse(model=model)

    if os.getenv("OPENAI_API_KEY"):
        from browser_use.beta import ChatOpenAI

        return ChatOpenAI(model=model.removeprefix("openai/"))

    raise RuntimeError("Set BROWSER_USE_API_KEY or OPENAI_API_KEY before running the browser agent")


def provider_name() -> str:
    if os.getenv("BROWSER_USE_API_KEY"):
        return "browser-use"
    if os.getenv("OPENAI_API_KEY"):
        return "openai"
    return "none"
