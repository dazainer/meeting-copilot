"""Extraction evaluation: measures precision, recall, F1 for action item extraction."""
from pathlib import Path

import pytest

from app.models import ActionItem
from app.services.pipeline import ingest_meeting
from evals.conftest import load_expected
from evals.reporting import record_result
from evals.scoring import match_action_items

# Mark all tests in this module as requiring Ollama
pytestmark = pytest.mark.extraction


def _print_results(transcript_name: str, results: dict):
    """Pretty-print evaluation results for a single transcript."""
    print(f"\n{'=' * 60}")
    print(f"  {transcript_name}")
    print(f"{'=' * 60}")
    print(f"  Extracted: {results['total_extracted']}  |  "
          f"Expected: {results['total_expected']}  |  "
          f"Matched: {results['true_positives']}")
    print(f"  Precision: {results['precision']:.3f}  |  "
          f"Recall: {results['recall']:.3f}  |  "
          f"F1: {results['f1']:.3f}")
    print()

    for detail in results["match_details"]:
        if detail["status"] == "MATCHED":
            print(f"  ✓ MATCHED (sim={detail['task_similarity']:.3f})")
            print(f"    Expected:  [{detail['expected_assignee']}] {detail['expected_task']}")
            print(f"    Extracted: {detail['extracted_task']}")
        else:
            print(f"  ✗ MISSED (best_score={detail['best_score']:.3f})")
            print(f"    Expected: [{detail['expected_assignee']}] {detail['expected_task']}")
            if "closest_extracted" in detail:
                print(f"    Closest:  {detail['closest_extracted']}")
        print()

    for s in results["spurious"]:
        print(f"  ? SPURIOUS")
        print(f"    Extracted: [{s['extracted_assignee']}] {s['extracted_task']}")
        print()


class TestExtractionQuality:
    """Test action item extraction quality across all transcripts."""

    @pytest.fixture(autouse=True)
    def setup(self, db):
        self.db = db

    def _ingest_and_evaluate(self, transcript_num: int, transcript_name: str) -> dict:
        """Ingest a transcript, extract action items, and evaluate."""
        test_data = Path(__file__).parent / "test_data"
        text = (test_data / f"transcript_0{transcript_num}.txt").read_text()
        expected_data = load_expected(transcript_num)

        # Ingest through full pipeline (chunk + embed + extract)
        result = ingest_meeting(
            title=f"Extraction Eval - {transcript_name}",
            transcript=text,
            db=self.db,
        )
        meeting_id = result["meeting_id"]

        # Get extracted action items
        extracted_items = (
            self.db.query(ActionItem)
            .filter(ActionItem.meeting_id == meeting_id)
            .all()
        )
        extracted = [
            {
                "assignee": item.assignee,
                "task": item.task,
                "deadline": item.deadline,
                "priority": item.priority,
            }
            for item in extracted_items
        ]

        results = match_action_items(extracted, expected_data["expected_action_items"])
        _print_results(transcript_name, results)
        return results

    def test_transcript_01_extraction(self):
        """Eval extraction for sprint planning transcript."""
        results = self._ingest_and_evaluate(1, "Sprint Planning")
        record_result("extraction", "Sprint Planning", results)
        assert results["total_expected"] > 0, "Transcript 01 is missing expected action items"

    def test_transcript_02_extraction(self):
        """Eval extraction for design review transcript."""
        results = self._ingest_and_evaluate(2, "Design Review")
        record_result("extraction", "Design Review", results)
        assert results["total_expected"] > 0, "Transcript 02 is missing expected action items"

    def test_transcript_03_extraction(self):
        """Eval extraction for 1-on-1 feedback transcript."""
        results = self._ingest_and_evaluate(3, "1-on-1 Feedback")
        record_result("extraction", "1-on-1 Feedback", results)
        assert results["total_expected"] > 0, "Transcript 03 is missing expected action items"

    def test_overall_extraction(self):
        """Eval overall extraction F1 across all transcripts."""
        test_data = Path(__file__).parent / "test_data"
        all_extracted = []
        all_expected = []

        for i, name in [(1, "Sprint Planning"), (2, "Design Review"), (3, "1-on-1 Feedback")]:
            text = (test_data / f"transcript_0{i}.txt").read_text()
            expected_data = load_expected(i)

            result = ingest_meeting(
                title=f"Extraction Eval Overall - {name}",
                transcript=text,
                db=self.db,
            )

            items = (
                self.db.query(ActionItem)
                .filter(ActionItem.meeting_id == result["meeting_id"])
                .all()
            )
            extracted = [
                {"assignee": it.assignee, "task": it.task,
                 "deadline": it.deadline, "priority": it.priority}
                for it in items
            ]
            all_extracted.extend(extracted)
            all_expected.extend(expected_data["expected_action_items"])

        results = match_action_items(all_extracted, all_expected)

        print(f"\n{'=' * 60}")
        print(f"  OVERALL EXTRACTION RESULTS")
        print(f"{'=' * 60}")
        print(f"  Total extracted: {results['total_extracted']}")
        print(f"  Total expected:  {results['total_expected']}")
        print(f"  True positives:  {results['true_positives']}")
        print(f"  Precision: {results['precision']:.3f}")
        print(f"  Recall:    {results['recall']:.3f}")
        print(f"  F1:        {results['f1']:.3f}")

        record_result("extraction", "overall", results, overall=True)
        assert results["f1"] > 0.3, f"Overall F1 {results['f1']:.3f} below 0.3 threshold"
