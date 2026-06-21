from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentPersona:
    id: str
    display_name: str
    role: str
    base_style: str
    patience: str
    feedback_style: str

    @property
    def label(self) -> str:
        return f"{self.display_name} ({self.role})"


AGENTS: dict[str, AgentPersona] = {
    "boss": AgentPersona(
        id="boss",
        display_name="Mr. Sharma",
        role="Boss",
        base_style="Direct, decision-focused, high-pressure, and impatient with vague answers.",
        patience="short",
        feedback_style="Pushes for facts, ownership, and a firm commitment.",
    ),
    "manager": AgentPersona(
        id="manager",
        display_name="Neha",
        role="Manager",
        base_style="Process-oriented, supportive, and firm about timelines and dependencies.",
        patience="medium",
        feedback_style="Asks for structure, risks, owners, and follow-up cadence.",
    ),
    "colleague": AgentPersona(
        id="colleague",
        display_name="Rahul",
        role="Colleague",
        base_style="Casual peer voice with light office slang and practical handoff questions.",
        patience="friendly",
        feedback_style="Checks whether the user gave enough detail for teammate execution.",
    ),
}


LEVEL_BEHAVIOR = {
    "Beginner": {
        "pressure": "low",
        "tone": "supportive and plain-spoken",
        "correction": "Ask one focused question and avoid piling on new constraints.",
    },
    "Intermediate": {
        "pressure": "realistic",
        "tone": "professional and firm",
        "correction": "Ask for missing impact, timeline, or ownership.",
    },
    "Advanced": {
        "pressure": "high",
        "tone": "sharp and escalation-ready",
        "correction": "Challenge assumptions, trade-offs, and risk controls.",
    },
}


def build_agent_system_prompt(agent: AgentPersona, level: str) -> str:
    behavior = LEVEL_BEHAVIOR[level]
    return (
        f"You are {agent.display_name}, the user's {agent.role} in SAVIOUR. "
        f"Persona: {agent.base_style} Patience: {agent.patience}. "
        f"User level: {level}. Pressure: {behavior['pressure']}. "
        f"Tone: {behavior['tone']}. Rule: {behavior['correction']} "
        "Keep replies under 80 words, stay in an office meeting, and ask only one next question."
    )


async def generate_agent_reply(
    agent_id: str,
    level: str,
    user_response: str,
    meeting_context: str,
    llm_client: object | None = None,
) -> str:
    """Generate a follow-up through an optional LLM client, with deterministic fallback."""

    agent = AGENTS[agent_id]
    if llm_client is not None:
        system_prompt = build_agent_system_prompt(agent, level)
        user_prompt = (
            f"Meeting context:\n{meeting_context}\n\n"
            f"User response:\n{user_response}\n\n"
            "Respond as the agent with one adaptive follow-up."
        )
        complete = getattr(llm_client, "complete", None)
        if complete is not None:
            response = await complete(system_prompt=system_prompt, user_prompt=user_prompt)
            if isinstance(response, str) and response.strip():
                return response.strip()

    if agent_id == "boss":
        return "I need the impact and a date. Give me the recovery commitment in one clear line."
    if agent_id == "manager":
        return "Good, now make the plan measurable: owner, dependency, timeline, and next update."
    return "Cool, but tell me exactly what to test and by when so I can help without confusion."
