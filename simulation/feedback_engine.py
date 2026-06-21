from __future__ import annotations

from typing import Any


def build_rewritten_response(prompt: str, answer: str, level: str) -> str:
    lower_prompt = prompt.lower()
    if "test" in lower_prompt or "handoff" in lower_prompt or "verification" in lower_prompt:
        return (
            "Please test the login flow, dashboard filters, export, and error states first because these carry the "
            "highest client impact. Record each defect with steps, screenshot evidence, and severity. Share the "
            "results by 3 PM today so I can decide whether the build is safe for the client update."
        )
    if "trade" in lower_prompt or "ships" in lower_prompt or "timeline" in lower_prompt:
        return (
            "First, I will ship the stable dashboard view and hold the export enhancement for the next patch because "
            "the dashboard view solves the client's immediate reporting need. The risk is regression in filters, so "
            "I will add focused testing and escalate immediately if login, filters, or export fail again."
        )
    if "cause" in lower_prompt or "delay" in lower_prompt or "commitment" in lower_prompt:
        pressure = "I understand this affects the client commitment. " if level == "Advanced" else ""
        return (
            f"{pressure}The delay happened because final testing found a reporting-filter defect. The impact is a "
            "two-day slip for the dashboard release. I own the fix, will complete it today, verify the build tomorrow "
            "morning, and send the next status update by 4 PM."
        )
    return (
        "I understand the concern. My recommendation is to confirm the impact, explain the reason clearly, propose "
        "one practical next step, and agree on the next update time so everyone knows what will happen next."
    )


def build_session_feedback(level: str, simulation_scores: list[dict[str, Any]]) -> dict[str, Any]:
    if not simulation_scores:
        return {
            "weakestPrompt": "",
            "weakestResponse": "",
            "rewrittenBetterVersion": "",
        }
    weakest = min(simulation_scores, key=lambda item: int(item["overall"]))
    prompt = str(weakest["prompt_text"])
    answer = str(weakest["answer_text"])
    return {
        "weakestPrompt": prompt,
        "weakestResponse": answer,
        "rewrittenBetterVersion": build_rewritten_response(prompt, answer, level),
    }
