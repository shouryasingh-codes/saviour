from __future__ import annotations

from scoring.assessment_engine import ASSESSMENT_QUESTIONS as SOURCE_ASSESSMENT_QUESTIONS
from simulation.adaptive_engine import build_opening_messages, build_simulation_turns

from .models import Question


ASSESSMENT_QUESTIONS = tuple(
    Question(
        id=question.id,
        prompt=question.prompt,
        focus=question.focus,
        expected_signals=question.expected_signals,
        guidance=question.guidance,
    )
    for question in SOURCE_ASSESSMENT_QUESTIONS
)

OPENING_MESSAGES = {
    "Beginner": build_opening_messages("Beginner"),
    "Intermediate": build_opening_messages("Intermediate"),
    "Advanced": build_opening_messages("Advanced"),
}

SIMULATION_TURNS = {
    "Beginner": build_simulation_turns("Beginner"),
    "Intermediate": build_simulation_turns("Intermediate"),
    "Advanced": build_simulation_turns("Advanced"),
}
