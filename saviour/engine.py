from __future__ import annotations

from pathlib import Path
from statistics import mean
from typing import Any

from .content import ASSESSMENT_QUESTIONS, OPENING_MESSAGES, SIMULATION_TURNS
from .database import Database
from .models import ScoreResult
from .scoring import score_answer
from scoring.assessment_engine import extract_nlp_features
from scoring.level_detector import LevelDetector
from simulation.feedback_engine import build_session_feedback


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LEVEL_MODEL = PROJECT_ROOT / "scoring" / "xgboost_level_detector.pkl"


class SaviourEngine:
    def __init__(self, db_path: str) -> None:
        self.db = Database(db_path)
        self.level_detector = LevelDetector(DEFAULT_LEVEL_MODEL)

    def create_session(self) -> dict[str, Any]:
        session = self.db.create_session()
        return {
            "sessionId": session["id"],
            "questions": [question.public_dict() for question in ASSESSMENT_QUESTIONS],
        }

    def submit_assessment(self, session_id: str, answers: dict[str, str]) -> dict[str, Any]:
        session = self.db.get_session(session_id)
        if session["status"] != "assessment":
            raise ValueError("Assessment has already been submitted for this session.")

        missing = [question.id for question in ASSESSMENT_QUESTIONS if not answers.get(question.id, "").strip()]
        if missing:
            raise ValueError("Please answer all five communication questions.")

        score_results: list[tuple[str, ScoreResult]] = []
        extracted_features = []
        assessment_answers = []
        for question in ASSESSMENT_QUESTIONS:
            answer = answers[question.id].strip()
            assessment_answers.append(answer)
            extracted_features.append(extract_nlp_features(answer, question.expected_signals))
            score = score_answer(
                question.prompt,
                answer,
                question.focus,
                question.expected_signals,
            )
            self.db.add_score(session_id, "assessment", question.id, question.prompt, answer, score)
            score_results.append((question.id, score))

        overall = round(mean(score.overall for _, score in score_results))
        level = self.level_detector.detect_level(
            extracted_features,
            [score for _, score in score_results],
            overall,
            assessment_answers,
        )
        self.db.set_assessment_result(session_id, level, overall)
        return {
            "level": level,
            "overall": overall,
            "detectorMode": self.level_detector.mode,
            "scores": [
                {"questionId": question_id, **score.as_dict()}
                for question_id, score in score_results
            ],
            "message": self._level_message(level),
        }

    def start_simulation(self, session_id: str) -> dict[str, Any]:
        session = self.db.get_session(session_id)
        if session["status"] not in {"assessed", "simulation"}:
            raise ValueError("Complete the assessment before entering the simulation.")
        level = str(session["level"])
        turns = SIMULATION_TURNS[level]

        if session["status"] == "assessed":
            self.db.start_simulation(session_id)
            for index, (role, text) in enumerate(OPENING_MESSAGES[level]):
                self.db.add_message(session_id, "simulation", role, text, index)
            self.db.add_message(session_id, "simulation", turns[0].role, turns[0].prompt, len(OPENING_MESSAGES[level]))

        return {
            "level": level,
            "messages": self.db.list_messages(session_id),
            "turnNumber": int(self.db.get_session(session_id)["current_turn"]) + 1,
            "totalTurns": len(turns),
        }

    def reply_to_simulation(self, session_id: str, answer: str) -> dict[str, Any]:
        session = self.db.get_session(session_id)
        if session["status"] != "simulation":
            raise ValueError("The simulation is not active.")
        if not answer.strip():
            raise ValueError("Write a response before submitting.")

        level = str(session["level"])
        turns = SIMULATION_TURNS[level]
        turn_index = int(session["current_turn"])
        current_turn = turns[turn_index]
        score = score_answer(
            current_turn.prompt,
            answer.strip(),
            current_turn.focus,
            current_turn.expected_signals,
            level,
        )
        self.db.add_message(session_id, "simulation", "You", answer.strip(), 10 + turn_index * 2)
        self.db.add_score(
            session_id,
            "simulation",
            current_turn.id,
            current_turn.prompt,
            answer.strip(),
            score,
        )

        next_index = turn_index + 1
        completed = next_index >= len(turns)
        if completed:
            simulation_scores = self.db.list_scores(session_id, "simulation")
            simulation_average = round(mean(int(item["overall"]) for item in simulation_scores))
            self.db.complete_simulation(session_id, simulation_average)
        else:
            next_turn = turns[next_index]
            self.db.set_turn(session_id, next_index)
            self.db.add_message(session_id, "simulation", next_turn.role, next_turn.prompt, 11 + turn_index * 2)

        payload: dict[str, Any] = {
            "completed": completed,
            "latestScore": score.as_dict(),
            "messages": self.db.list_messages(session_id),
            "turnNumber": min(next_index + 1, len(turns)),
            "totalTurns": len(turns),
        }
        if completed:
            payload["summary"] = self.summary(session_id)
        return payload

    def summary(self, session_id: str) -> dict[str, Any]:
        session = self.db.get_session(session_id)
        if session["status"] != "completed":
            raise ValueError("Finish the simulation to view a session summary.")
        simulation_scores = self.db.list_scores(session_id, "simulation")
        criteria_names = (
            "confidence",
            "grammar",
            "clarity",
            "structure",
            "technical_explanation",
            "relevance",
        )
        criteria = {
            name: round(mean(int(score["criteria"][name]) for score in simulation_scores))
            for name in criteria_names
        }
        strongest = max(criteria, key=criteria.get)
        weakest = min(criteria, key=criteria.get)
        improvement = min(
            simulation_scores,
            key=lambda item: int(item["overall"]),
        )["improvements"]
        rewrite_feedback = build_session_feedback(str(session["level"]), simulation_scores)
        return {
            "level": session["level"],
            "assessmentScore": session["assessment_score"],
            "simulationScore": session["simulation_score"],
            "criteria": criteria,
            "strongestSkill": self._pretty_skill(strongest),
            "weakestSkill": self._pretty_skill(weakest),
            "nextSuggestion": improvement[0] if improvement else "Keep practising clear, specific updates.",
            "progressHint": self._progress_hint(str(session["level"]), int(session["simulation_score"])),
            **rewrite_feedback,
        }

    @staticmethod
    def _pretty_skill(skill: str) -> str:
        return {
            "confidence": "Confidence",
            "grammar": "Readable language",
            "clarity": "Clarity",
            "structure": "Structure",
            "technical_explanation": "Technical explanation",
            "relevance": "Relevance",
        }[skill]

    @staticmethod
    def _level_message(level: str) -> str:
        return {
            "Beginner": "We will practise clear updates with supportive prompts.",
            "Intermediate": "You will handle a realistic project-delay discussion.",
            "Advanced": "You will face escalation pressure and trade-off questions.",
        }[level]

    @staticmethod
    def _progress_hint(level: str, score: int) -> str:
        if level == "Beginner" and score >= 62:
            return "You are building the control needed for Intermediate level."
        if level == "Intermediate" and score >= 72:
            return "You are close to Advanced-level meeting pressure."
        if level == "Advanced" and score >= 76:
            return "You handled an Advanced room well. Keep sharpening concise decisions."
        return "Repeat the room once more and focus on your weakest skill."
