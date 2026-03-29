"""Scoring functions for action item extraction evaluation."""
from difflib import SequenceMatcher


def fuzzy_match(str_a: str, str_b: str) -> float:
    """Compute similarity between two strings using token overlap + sequence matching.

    Returns a score between 0 and 1. Combines SequenceMatcher ratio with
    token-level Jaccard similarity for robustness against word reordering.
    """
    if not str_a or not str_b:
        return 0.0

    a_lower = str_a.lower().strip()
    b_lower = str_b.lower().strip()

    # SequenceMatcher for substring/order-sensitive similarity
    seq_ratio = SequenceMatcher(None, a_lower, b_lower).ratio()

    # Token overlap (Jaccard) for order-insensitive similarity
    tokens_a = set(a_lower.split())
    tokens_b = set(b_lower.split())
    if tokens_a or tokens_b:
        jaccard = len(tokens_a & tokens_b) / len(tokens_a | tokens_b)
    else:
        jaccard = 0.0

    # Weight: 60% sequence, 40% token overlap
    return 0.6 * seq_ratio + 0.4 * jaccard


def assignee_match(extracted: str, expected: str) -> bool:
    """Check if assignee names match (case-insensitive, flexible)."""
    if not extracted or not expected:
        return False
    return extracted.strip().lower() == expected.strip().lower()


def match_action_items(extracted: list[dict], expected: list[dict]) -> dict:
    """Match extracted action items against expected ones.

    For each expected item, find the best matching extracted item where:
      - task fuzzy_match > 0.5
      - assignee matches (case-insensitive)

    Returns dict with precision, recall, F1, and per-item details.
    """
    matched_expected = []
    matched_extracted_indices = set()
    match_details = []

    for exp in expected:
        best_score = 0.0
        best_idx = -1
        best_extracted = None

        for i, ext in enumerate(extracted):
            if i in matched_extracted_indices:
                continue

            # Check assignee first
            if not assignee_match(ext.get("assignee", ""), exp.get("assignee", "")):
                continue

            # Compute task similarity
            score = fuzzy_match(ext.get("task", ""), exp.get("task", ""))
            if score > best_score:
                best_score = score
                best_idx = i
                best_extracted = ext

        if best_score > 0.5 and best_idx >= 0:
            matched_expected.append(exp)
            matched_extracted_indices.add(best_idx)
            match_details.append({
                "status": "MATCHED",
                "expected_assignee": exp["assignee"],
                "expected_task": exp["task"],
                "extracted_task": best_extracted["task"],
                "task_similarity": best_score,
            })
        else:
            detail = {
                "status": "MISSED",
                "expected_assignee": exp["assignee"],
                "expected_task": exp["task"],
                "best_score": best_score,
            }
            if best_extracted:
                detail["closest_extracted"] = best_extracted["task"]
            match_details.append(detail)

    # Spurious extractions (extracted but not matched to any expected)
    spurious = []
    for i, ext in enumerate(extracted):
        if i not in matched_extracted_indices:
            spurious.append({
                "status": "SPURIOUS",
                "extracted_assignee": ext.get("assignee", ""),
                "extracted_task": ext.get("task", ""),
            })

    true_positives = len(matched_expected)
    precision = true_positives / len(extracted) if extracted else 0.0
    recall = true_positives / len(expected) if expected else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "true_positives": true_positives,
        "total_extracted": len(extracted),
        "total_expected": len(expected),
        "missed_count": len(expected) - true_positives,
        "spurious_count": len(spurious),
        "match_details": match_details,
        "spurious": spurious,
    }
