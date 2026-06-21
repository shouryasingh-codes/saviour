from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from saviour.engine import SaviourEngine
from saviour.scoring import assign_level, score_answer


class ScoringTests(unittest.TestCase):
    def test_short_response_is_off_topic(self) -> None:
        score = score_answer(
            "Explain your delivery plan.",
            "Not sure.",
            "clarity",
            ("plan", "delivery"),
        )
        self.assertEqual(score.label, "Off-topic")
        self.assertLess(score.overall, 30)

    def test_level_thresholds_match_mvp_rules(self) -> None:
        self.assertEqual(assign_level(39), "Beginner")
        self.assertEqual(assign_level(40), "Intermediate")
        self.assertEqual(assign_level(70), "Intermediate")
        self.assertEqual(assign_level(71), "Advanced")


class SessionFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        temp_root = Path(__file__).resolve().parents[1] / "data"
        temp_root.mkdir(parents=True, exist_ok=True)
        self.temporary_directory = tempfile.TemporaryDirectory(dir=temp_root)
        db_path = Path(self.temporary_directory.name) / "test.db"
        self.engine = SaviourEngine(str(db_path))

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def test_complete_assessment_simulation_and_summary_flow(self) -> None:
        session = self.engine.create_session()
        session_id = session["sessionId"]
        self.assertEqual(len(session["questions"]), 5)
        assessment = self.engine.submit_assessment(
            session_id,
            {
                "introduction": (
                    "I am a backend developer with experience delivering reliable APIs. "
                    "My strength is explaining risks early. I will help the team by "
                    "reviewing integrations and delivering tested changes on time."
                ),
                "delay_update": (
                    "I will inform my manager today that testing uncovered a blocking issue. "
                    "The impact is a two day delay for the client release. My plan is to fix "
                    "the issue, complete testing by Thursday, and provide an update at 4 PM."
                ),
                "stakeholder_conflict": (
                    "I will first acknowledge the stakeholder concern and ask which risk matters most. "
                    "Then I will compare the options with data, explain the impact, and align on the "
                    "next decision before the meeting ends."
                ),
                "client_email_rewrite": (
                    "Testing found issues in the feature that affect release quality. I own the fix "
                    "and will share a revised timeline today. The current plan is to complete the "
                    "changes, verify them, and update you before the next release checkpoint."
                ),
                "technical_explanation": (
                    "An API is like a waiter between a customer and a kitchen. For example, "
                    "when a user requests account data, the API takes the request to the "
                    "system and returns only the needed information safely."
                ),
            },
        )
        self.assertIn(assessment["level"], {"Intermediate", "Advanced"})
        self.assertEqual(len(assessment["scores"]), 5)
        self.assertIn(assessment["detectorMode"], {"simulated-xgboost", "xgboost-json-model"})

        room = self.engine.start_simulation(session_id)
        self.assertEqual(room["totalTurns"], 3)
        self.assertEqual(len(room["messages"]), 4)

        replies = (
            (
                "The release is delayed because the reporting filter failed final testing. "
                "The client cannot use the dashboard on the agreed date. I will correct the "
                "query today, verify the build, and deliver a tested version by Thursday."
            ),
            (
                "First I will finish the fix today, then hand the build to testing tomorrow. "
                "The dependency is test coverage from my colleague. I will review results "
                "before the client update and raise any risk immediately."
            ),
            (
                "Please test login, report filters, and export because those paths carry the "
                "highest client impact. Record each defect with evidence and report results "
                "to me by 3 PM so I can make the delivery decision."
            ),
        )
        final_response = None
        for answer in replies:
            final_response = self.engine.reply_to_simulation(session_id, answer)

        self.assertIsNotNone(final_response)
        self.assertTrue(final_response["completed"])
        summary = final_response["summary"]
        self.assertGreater(summary["simulationScore"], 0)
        self.assertIn("strongestSkill", summary)
        self.assertIn("nextSuggestion", summary)
        self.assertIn("rewrittenBetterVersion", summary)

    def test_assessment_requires_every_answer(self) -> None:
        session_id = self.engine.create_session()["sessionId"]
        with self.assertRaises(ValueError):
            self.engine.submit_assessment(session_id, {"introduction": "I will contribute clearly."})


if __name__ == "__main__":
    unittest.main()
