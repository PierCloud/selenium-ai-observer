from app.schemas import DiagnosticResponse, TestObservationRequest


class DeterministicDiagnosticService:
    def diagnose(self, observation: TestObservationRequest) -> DiagnosticResponse:
        causes: list[str] = []
        actions: list[str] = []

        exception = (observation.exception or "").lower()
        console_text = " ".join(observation.console_logs).lower()
        network_text = " ".join(observation.network_errors).lower()

        if observation.network_errors:
            causes.append("Network errors were reported during the test step.")
            actions.append("Inspect failed requests, status codes, and test data setup.")

        if "timeout" in exception or "timeout" in console_text or "timeout" in network_text:
            causes.append("The failure may be related to timing or an async page state.")
            actions.append("Check waits, loading indicators, and backend response times.")

        if "nosuchelement" in exception or "no such element" in exception:
            causes.append("The target element was not available through the expected locator.")
            actions.append("Capture DOM and screenshot, then verify locator stability.")

        if "staleelement" in exception or "stale element" in exception:
            causes.append("The page changed after the element was located.")
            actions.append("Re-locate the element after navigation or dynamic rendering.")

        if "assertion" in exception or "expected" in exception:
            causes.append("A functional assertion failed after the page interaction.")
            actions.append("Compare expected data with actual page state and test fixtures.")

        if observation.screenshot_base64 and not causes:
            causes.append("Screenshot was captured, but no textual failure signal was detected.")
            actions.append("Run AI or visual analysis on the captured screenshot.")

        if not causes:
            causes.append("No obvious failure category was detected from the submitted event.")
            actions.append("Include exception, console logs, network errors, DOM, and screenshot for stronger diagnosis.")

        severity = "high" if observation.exception or observation.network_errors else "info"
        summary = build_summary(observation, causes)

        return DiagnosticResponse(
            status="completed",
            summary=summary,
            probable_causes=causes,
            recommended_actions=actions,
            severity=severity,
        )


def build_summary(observation: TestObservationRequest, causes: list[str]) -> str:
    location = observation.url or observation.page_title or "unknown page"
    step = observation.step_name or "unknown step"
    return f"{observation.test_name} failed or emitted an event at step '{step}' on {location}. {causes[0]}"
