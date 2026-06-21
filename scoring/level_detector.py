from __future__ import annotations

from pathlib import Path
from statistics import mean
from typing import TYPE_CHECKING, Any, Iterable

if TYPE_CHECKING:
    from saviour.models import ScoreResult

from .assessment_engine import NLPFeatures
from .model_features import aggregate_model_features
from .scoring_logic import assign_level


FEATURE_ORDER = (
    "sentiment",
    "clarity",
    "word_count",
    "sentence_count",
    "grammar",
    "structure",
    "filler_ratio",
    "expected_signal_hits",
    "answer_score",
)


class LevelDetector:
    """Detect communication level using a packaged model or a deterministic fallback."""

    def __init__(self, model_path: str | Path | None = None) -> None:
        self.artifact_dir = Path(model_path).parent if model_path else Path(__file__).resolve().parent
        self.model_path = self.artifact_dir / "saviour_xgb_model.json"
        self.model = self._load_xgboost_model(self.model_path)
        self.label_encoder = self._load_joblib_artifact(self.artifact_dir / "label_encoder.pkl")
        self.quantile_transformer = self._load_joblib_artifact(self.artifact_dir / "quantile_transformer.pkl")
        self.feature_order = self._load_joblib_artifact(self.artifact_dir / "feature_order.pkl")
        if not isinstance(self.feature_order, list):
            self.feature_order = []

    @property
    def mode(self) -> str:
        if self._has_real_model:
            return "xgboost-json-model"
        return "simulated-xgboost"

    @property
    def _has_real_model(self) -> bool:
        return bool(
            self.model is not None
            and self.label_encoder is not None
            and self.quantile_transformer is not None
            and self.feature_order
        )

    def detect_level(
        self,
        features: Iterable[NLPFeatures],
        scores: Iterable["ScoreResult"],
        fallback_score: int,
        answers: Iterable[str] | None = None,
    ) -> str:
        feature_rows = list(features)
        score_rows = list(scores)
        answer_rows = list(answers or [])
        if self._has_real_model and answer_rows:
            try:
                model_vector = aggregate_model_features(answer_rows, self.feature_order)
                model_frame = self._feature_frame(model_vector)
                transformed = self.quantile_transformer.transform(model_frame)
                prediction_encoded = self.model.predict(transformed)[0]
                prediction_label = self.label_encoder.inverse_transform([int(prediction_encoded)])[0]
                return self._quality_label_to_level(str(prediction_label))
            except Exception:
                return assign_level(fallback_score)
        return self._simulated_prediction(feature_rows, score_rows, fallback_score)

    def _build_feature_vector(self, features: list[NLPFeatures], scores: list["ScoreResult"]) -> list[float]:
        aggregate = {
            "sentiment": mean(item.sentiment for item in features),
            "clarity": mean(item.clarity for item in features),
            "word_count": mean(item.word_count for item in features),
            "sentence_count": mean(item.sentence_count for item in features),
            "grammar": mean(item.grammar for item in features),
            "structure": mean(item.structure for item in features),
            "filler_ratio": mean(item.filler_ratio for item in features),
            "expected_signal_hits": mean(item.expected_signal_hits for item in features),
            "answer_score": mean(item.overall for item in scores),
        }
        return [float(aggregate[name]) for name in FEATURE_ORDER]

    def _simulated_prediction(
        self,
        features: list[NLPFeatures],
        scores: list["ScoreResult"],
        fallback_score: int,
    ) -> str:
        if not features or not scores:
            return assign_level(fallback_score)

        feature_vector = self._build_feature_vector(features, scores)
        feature_map = dict(zip(FEATURE_ORDER, feature_vector))
        model_like_score = (
            feature_map["answer_score"] * 0.64
            + feature_map["clarity"] * 12
            + feature_map["grammar"] * 8
            + feature_map["structure"] * 10
            + min(8, feature_map["expected_signal_hits"])
            - min(8, feature_map["filler_ratio"] * 50)
        )
        return assign_level(round(model_like_score))

    @staticmethod
    def _load_joblib_artifact(path: Path) -> Any | None:
        if not path.exists():
            return None
        try:
            import joblib
        except ImportError:
            return None
        try:
            return joblib.load(path)
        except Exception:
            return None

    @staticmethod
    def _load_xgboost_model(path: Path) -> Any | None:
        if not path.exists():
            return None
        try:
            from xgboost import XGBClassifier
        except ImportError:
            return None
        model = XGBClassifier()
        model.load_model(str(path))
        return model

    def _feature_frame(self, model_vector: list[float]) -> Any:
        try:
            import pandas as pd
        except ImportError:
            return [model_vector]
        return pd.DataFrame([model_vector], columns=self.feature_order)

    @staticmethod
    def _quality_label_to_level(label: str) -> str:
        normalized = label.strip().lower()
        if normalized == "strong":
            return "Advanced"
        if normalized == "moderate":
            return "Intermediate"
        if normalized in {"weak", "off-topic", "off topic", "offtopic"}:
            return "Beginner"
        return "Intermediate"

    @staticmethod
    def _normalize_prediction(prediction: object) -> str:
        if isinstance(prediction, str) and prediction in {"Beginner", "Intermediate", "Advanced"}:
            return prediction
        label_map = {0: "Beginner", 1: "Intermediate", 2: "Advanced"}
        try:
            return label_map[int(prediction)]
        except (KeyError, TypeError, ValueError):
            return "Intermediate"
