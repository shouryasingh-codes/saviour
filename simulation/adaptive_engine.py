from __future__ import annotations

from saviour.models import MeetingTurn

from .simulation_agents import AGENTS


def build_opening_messages(level: str) -> tuple[tuple[str, str], ...]:
    if level == "Beginner":
        return (
            (AGENTS["boss"].label, "Good morning. We need a simple and honest update on the delayed dashboard release."),
            (AGENTS["manager"].label, "Take your time. Tell us what happened, what it affects, and what you will do next."),
            (AGENTS["colleague"].label, "I can help with testing once the next build is ready. Bas tell me the exact scope."),
        )
    if level == "Advanced":
        return (
            (
                AGENTS["boss"].label,
                "The dashboard missed its promised date and the client is escalating. I need facts, ownership, and a recovery commitment.",
            ),
            (
                AGENTS["manager"].label,
                "We need trade-offs, risk control, and a message we can take to the client today.",
            ),
            (AGENTS["colleague"].label, "I can support one path only, so prioritize precisely."),
        )
    return (
        (AGENTS["boss"].label, "The client dashboard release has slipped. I need a decision-ready status update."),
        (AGENTS["manager"].label, "Cover impact, ownership, and the recovery timeline so we can reset expectations."),
        (AGENTS["colleague"].label, "I have testing bandwidth today, but I need a clear handoff time."),
    )


def build_simulation_turns(level: str) -> tuple[MeetingTurn, ...]:
    if level == "Beginner":
        return (
            MeetingTurn(
                id="boss_update",
                role=AGENTS["boss"].label,
                prompt="What caused the delay, and what is your next action?",
                focus="clarity",
                expected_signals=("because", "delay", "issue", "next", "today", "complete", "test"),
            ),
            MeetingTurn(
                id="manager_plan",
                role=AGENTS["manager"].label,
                prompt="Please give a simple plan with a new completion time and one support need.",
                focus="structure",
                expected_signals=("plan", "complete", "time", "by", "need", "support", "test", "update"),
            ),
            MeetingTurn(
                id="colleague_handoff",
                role=AGENTS["colleague"].label,
                prompt="What exactly should I test, and when should I report results back to you?",
                focus="technical_explanation",
                expected_signals=("test", "check", "report", "result", "dashboard", "today", "bug", "build"),
            ),
        )

    if level == "Advanced":
        return (
            MeetingTurn(
                id="boss_update",
                role=AGENTS["boss"].label,
                prompt="The client is escalating. Defend the new delivery commitment with impact and risk controls.",
                focus="confidence",
                expected_signals=("client", "impact", "risk", "control", "commit", "deliver", "escalat", "mitigate"),
            ),
            MeetingTurn(
                id="manager_plan",
                role=AGENTS["manager"].label,
                prompt="Choose what ships now versus later, justify the trade-off, and define escalation triggers.",
                focus="structure",
                expected_signals=("ship", "later", "trade", "priority", "trigger", "risk", "scope", "because"),
            ),
            MeetingTurn(
                id="colleague_handoff",
                role=AGENTS["colleague"].label,
                prompt="Specify the highest-risk verification path, acceptance evidence, and handoff deadline.",
                focus="technical_explanation",
                expected_signals=("risk", "verify", "acceptance", "evidence", "test", "deadline", "failure", "result"),
            ),
        )

    return (
        MeetingTurn(
            id="boss_update",
            role=AGENTS["boss"].label,
            prompt="State the cause, client impact, and recovery commitment for this two-day delay.",
            focus="clarity",
            expected_signals=("cause", "delay", "client", "impact", "commit", "deliver", "risk", "date"),
        ),
        MeetingTurn(
            id="manager_plan",
            role=AGENTS["manager"].label,
            prompt="Walk me through your revised timeline, dependency, and how you will prevent another slip.",
            focus="structure",
            expected_signals=("timeline", "dependency", "prevent", "review", "test", "update", "risk", "owner"),
        ),
        MeetingTurn(
            id="colleague_handoff",
            role=AGENTS["colleague"].label,
            prompt="Give me a precise testing handoff: scope, priority defects, and reporting deadline.",
            focus="technical_explanation",
            expected_signals=("scope", "priority", "defect", "test", "report", "deadline", "build", "verify"),
        ),
    )
