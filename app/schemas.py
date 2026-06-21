from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class StrictBaseModel(BaseModel):
    class Config:
        extra = "forbid"


class QuestionSchema(StrictBaseModel):
    id: str
    prompt: str
    focus: str
    guidance: str


class ScoreSchema(StrictBaseModel):
    questionId: str | None = None
    overall: int = Field(..., ge=0, le=100)
    label: str
    criteria: dict[str, int]
    strengths: list[str]
    improvements: list[str]
    word_count: int = Field(..., ge=0)
    dimensions: dict[str, float] = Field(default_factory=dict)


class SessionCreateResponse(StrictBaseModel):
    sessionId: str
    questions: list[QuestionSchema]


class AssessmentSubmitRequest(StrictBaseModel):
    answers: dict[str, str] = Field(..., min_length=1)


class AssessmentResultResponse(StrictBaseModel):
    level: str
    overall: int = Field(..., ge=0, le=100)
    detectorMode: str
    scores: list[ScoreSchema]
    message: str


class StartSimulationResponse(StrictBaseModel):
    level: str
    messages: list[dict[str, Any]]
    turnNumber: int = Field(..., ge=1)
    totalTurns: int = Field(..., ge=1)


class ReplyRequest(StrictBaseModel):
    answer: str = Field(..., min_length=1, max_length=3000)


class SummaryResponse(StrictBaseModel):
    level: str
    assessmentScore: int
    simulationScore: int
    criteria: dict[str, int]
    strongestSkill: str
    weakestSkill: str
    nextSuggestion: str
    progressHint: str
    weakestPrompt: str
    weakestResponse: str
    rewrittenBetterVersion: str


class ReplyResponse(StrictBaseModel):
    completed: bool
    latestScore: ScoreSchema
    messages: list[dict[str, Any]]
    turnNumber: int = Field(..., ge=1)
    totalTurns: int = Field(..., ge=1)
    summary: SummaryResponse | None = None


class ErrorResponse(StrictBaseModel):
    error: str
