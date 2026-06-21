from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .models import ScoreResult


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self.connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    level TEXT,
                    assessment_score INTEGER,
                    simulation_score INTEGER,
                    current_turn INTEGER NOT NULL DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL REFERENCES sessions(id),
                    phase TEXT NOT NULL,
                    speaker_role TEXT NOT NULL,
                    message_text TEXT NOT NULL,
                    turn_number INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS scores (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL REFERENCES sessions(id),
                    phase TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    prompt_text TEXT NOT NULL,
                    answer_text TEXT NOT NULL,
                    overall INTEGER NOT NULL,
                    label TEXT NOT NULL,
                    criteria_json TEXT NOT NULL,
                    strengths_json TEXT NOT NULL,
                    improvements_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def create_session(self) -> dict[str, object]:
        session_id = uuid.uuid4().hex
        now = _now()
        with self.connection() as connection:
            connection.execute(
                """
                INSERT INTO sessions (id, created_at, updated_at, status)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, now, now, "assessment"),
            )
        return self.get_session(session_id)

    def get_session(self, session_id: str) -> dict[str, object]:
        with self.connection() as connection:
            row = connection.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
        if row is None:
            raise ValueError("Session not found.")
        return dict(row)

    def set_assessment_result(self, session_id: str, level: str, score: int) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                UPDATE sessions
                SET status = 'assessed', level = ?, assessment_score = ?, updated_at = ?
                WHERE id = ?
                """,
                (level, score, _now(), session_id),
            )

    def start_simulation(self, session_id: str) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                UPDATE sessions SET status = 'simulation', current_turn = 0, updated_at = ?
                WHERE id = ?
                """,
                (_now(), session_id),
            )

    def set_turn(self, session_id: str, turn: int) -> None:
        with self.connection() as connection:
            connection.execute(
                "UPDATE sessions SET current_turn = ?, updated_at = ? WHERE id = ?",
                (turn, _now(), session_id),
            )

    def complete_simulation(self, session_id: str, score: int) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                UPDATE sessions
                SET status = 'completed', simulation_score = ?, updated_at = ?
                WHERE id = ?
                """,
                (score, _now(), session_id),
            )

    def add_message(
        self,
        session_id: str,
        phase: str,
        speaker_role: str,
        message_text: str,
        turn_number: int,
    ) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                INSERT INTO messages
                    (session_id, phase, speaker_role, message_text, turn_number, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (session_id, phase, speaker_role, message_text, turn_number, _now()),
            )

    def list_messages(self, session_id: str, phase: str = "simulation") -> list[dict[str, object]]:
        with self.connection() as connection:
            rows = connection.execute(
                """
                SELECT speaker_role AS role, message_text AS text, turn_number AS turn
                FROM messages
                WHERE session_id = ? AND phase = ?
                ORDER BY id
                """,
                (session_id, phase),
            ).fetchall()
        return [dict(row) for row in rows]

    def add_score(
        self,
        session_id: str,
        phase: str,
        question_id: str,
        prompt: str,
        answer: str,
        score: ScoreResult,
    ) -> None:
        with self.connection() as connection:
            connection.execute(
                """
                INSERT INTO scores (
                    session_id, phase, question_id, prompt_text, answer_text,
                    overall, label, criteria_json, strengths_json,
                    improvements_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    phase,
                    question_id,
                    prompt,
                    answer,
                    score.overall,
                    score.label,
                    json.dumps(score.criteria),
                    json.dumps(score.strengths),
                    json.dumps(score.improvements),
                    _now(),
                ),
            )

    def list_scores(self, session_id: str, phase: str | None = None) -> list[dict[str, object]]:
        query = "SELECT * FROM scores WHERE session_id = ?"
        params: tuple[str, ...] = (session_id,)
        if phase:
            query += " AND phase = ?"
            params = (session_id, phase)
        query += " ORDER BY id"
        with self.connection() as connection:
            rows = connection.execute(query, params).fetchall()
        results: list[dict[str, object]] = []
        for row in rows:
            item = dict(row)
            item["criteria"] = json.loads(str(item.pop("criteria_json")))
            item["strengths"] = json.loads(str(item.pop("strengths_json")))
            item["improvements"] = json.loads(str(item.pop("improvements_json")))
            results.append(item)
        return results

