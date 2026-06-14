import json
import urllib.error
import urllib.request

from app.config import ObserverSettings
from app.diagnostics import DeterministicDiagnosticService
from app.schemas import DiagnosticResponse, TestObservationRequest


class DiagnosticLlmService:
    def __init__(self, settings: ObserverSettings) -> None:
        self._settings = settings
        self._fallback = DeterministicDiagnosticService()

    def diagnose(self, observation: TestObservationRequest) -> DiagnosticResponse:
        if self._settings.llm_provider == "ollama":
            return self._diagnose_with_ollama(observation)

        response = self._fallback.diagnose(observation)
        return response.model_copy(update={"provider": "deterministic"})

    def _diagnose_with_ollama(self, observation: TestObservationRequest) -> DiagnosticResponse:
        prompt = build_diagnostic_prompt(observation)
        body = {
            "model": self._settings.ollama_model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are a senior QA automation failure analyst. "
                        "Return concise JSON with keys: summary, probable_causes, "
                        "recommended_actions, severity."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
        }

        request = urllib.request.Request(
            f"{self._settings.ollama_base_url}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            fallback = self._fallback.diagnose(observation)
            return fallback.model_copy(
                update={
                    "provider": "deterministic-fallback",
                    "summary": f"{fallback.summary} Local LLM unavailable: {exc}",
                }
            )

        content = payload.get("message", {}).get("content", "")
        parsed = parse_json_content(content)
        if not parsed:
            fallback = self._fallback.diagnose(observation)
            return fallback.model_copy(
                update={
                    "provider": "ollama-unstructured",
                    "summary": content or fallback.summary,
                }
            )

        return DiagnosticResponse(
            status="completed",
            summary=str(parsed.get("summary", "")),
            probable_causes=as_string_list(parsed.get("probable_causes")),
            recommended_actions=as_string_list(parsed.get("recommended_actions")),
            severity=str(parsed.get("severity", "info")),
            provider="ollama",
        )


def build_diagnostic_prompt(observation: TestObservationRequest) -> str:
    payload = observation.model_dump(exclude={"screenshot_base64"})
    has_screenshot = bool(observation.screenshot_base64)
    return (
        "Analyze this Selenium/TestNG event. "
        "Screenshot is present: "
        f"{has_screenshot}. Event JSON:\n"
        f"{json.dumps(payload, indent=2, ensure_ascii=False)}"
    )


def parse_json_content(content: str) -> dict | None:
    cleaned = content.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        cleaned = cleaned.removeprefix("json").strip()

    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        return None


def as_string_list(value: object) -> list[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    if value:
        return [str(value)]
    return []
