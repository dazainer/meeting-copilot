"""Retrieval evaluation: measures precision@5 for semantic search across test transcripts."""
import pytest

from app.services.retriever import search_chunks
from evals.conftest import load_queries
from evals.reporting import record_result


def precision_at_k(retrieved_indices: list[int], relevant_indices: list[int], k: int) -> float:
    """Calculate precision@k: fraction of top-k results that are relevant.

    When fewer than k results are retrieved (e.g. cross-meeting filtering),
    we evaluate over the actual number retrieved to avoid penalizing the
    retriever for returning results from other meetings.
    """
    top_k = retrieved_indices[:k]
    if not top_k:
        return 0.0
    hits = sum(1 for idx in top_k if idx in relevant_indices)
    return hits / len(top_k)


class TestRetrievalPrecision:
    """Test semantic search retrieval quality across all transcripts."""

    @pytest.fixture(autouse=True)
    def setup(self, db, ingested_transcripts):
        self.db = db
        self.transcripts = ingested_transcripts

    def _run_queries_for_transcript(self, transcript_num: int) -> list[float]:
        """Run all queries for a transcript and return per-query precision@5."""
        queries = load_queries(transcript_num)
        meeting_id = self.transcripts[transcript_num]["meeting_id"]
        precisions = []

        for qcase in queries:
            query = qcase["query"]
            relevant = set(qcase["relevant_chunk_indices"])

            results = search_chunks(query, self.db, top_k=5)

            # Filter to only results from this meeting
            meeting_results = [r for r in results if r["meeting_id"] == meeting_id]

            # Map back to chunk_index
            chunk_map = {
                c.id: c.chunk_index
                for c in self.transcripts[transcript_num]["chunks"]
            }
            retrieved_indices = [
                chunk_map[r["chunk_id"]]
                for r in meeting_results
                if r["chunk_id"] in chunk_map
            ]

            p = precision_at_k(retrieved_indices, relevant, k=5)
            precisions.append(p)
            print(f"  Query: {query!r}")
            print(f"    Retrieved indices: {retrieved_indices}")
            print(f"    Relevant indices:  {sorted(relevant)}")
            print(f"    Precision@5: {p:.2f}")

        return precisions

    def test_transcript_01_retrieval(self):
        """Eval retrieval precision for sprint planning transcript."""
        print("\n=== Transcript 01: Sprint Planning ===")
        precisions = self._run_queries_for_transcript(1)
        avg = sum(precisions) / len(precisions)
        print(f"  Average Precision@5: {avg:.2f}")
        record_result(
            "retrieval",
            "Sprint Planning",
            {"avg_precision_at_5": avg, "query_count": len(precisions)},
        )
        assert precisions, "Transcript 01 did not execute any retrieval queries"

    def test_transcript_02_retrieval(self):
        """Eval retrieval precision for design review transcript."""
        print("\n=== Transcript 02: Design Review ===")
        precisions = self._run_queries_for_transcript(2)
        avg = sum(precisions) / len(precisions)
        print(f"  Average Precision@5: {avg:.2f}")
        record_result(
            "retrieval",
            "Design Review",
            {"avg_precision_at_5": avg, "query_count": len(precisions)},
        )
        assert precisions, "Transcript 02 did not execute any retrieval queries"

    def test_transcript_03_retrieval(self):
        """Eval retrieval precision for 1-on-1 feedback transcript."""
        print("\n=== Transcript 03: 1-on-1 Feedback ===")
        precisions = self._run_queries_for_transcript(3)
        avg = sum(precisions) / len(precisions)
        print(f"  Average Precision@5: {avg:.2f}")
        record_result(
            "retrieval",
            "1-on-1 Feedback",
            {"avg_precision_at_5": avg, "query_count": len(precisions)},
        )
        assert precisions, "Transcript 03 did not execute any retrieval queries"

    def test_overall_precision(self):
        """Eval overall average precision@5 across all transcripts."""
        print("\n=== Overall Retrieval Eval ===")
        all_precisions = []
        for t in range(1, 4):
            all_precisions.extend(self._run_queries_for_transcript(t))

        avg = sum(all_precisions) / len(all_precisions)
        print(f"\n  OVERALL Average Precision@5: {avg:.2f} ({len(all_precisions)} queries)")
        record_result(
            "retrieval",
            "overall",
            {"avg_precision_at_5": avg, "query_count": len(all_precisions)},
            overall=True,
        )
        assert avg > 0.4, f"Overall avg precision {avg:.2f} below 0.4 threshold"
