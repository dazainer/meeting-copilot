"""Helpers for persisting eval metrics to EVAL_RESULTS.md."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = PROJECT_ROOT / "EVAL_RESULTS.md"

_RESULTS: dict[str, dict[str, object]] = {
    "retrieval": {"transcripts": {}, "overall": None},
    "extraction": {"transcripts": {}, "overall": None},
}


def record_result(category: str, name: str, metrics: dict, *, overall: bool = False) -> None:
    """Record per-transcript or overall eval metrics for later reporting."""
    bucket = _RESULTS.setdefault(category, {"transcripts": {}, "overall": None})
    if overall:
        bucket["overall"] = dict(metrics)
    else:
        transcripts = bucket.setdefault("transcripts", {})
        transcripts[name] = dict(metrics)


def write_eval_results() -> Path:
    """Write the current eval results snapshot to the project root."""
    lines = [
        "# Eval Results",
        "",
        f"Generated: {datetime.now().isoformat(timespec='seconds')}",
        "",
    ]

    lines.extend(_render_retrieval_section())
    lines.extend(_render_extraction_section())

    REPORT_PATH.write_text("\n".join(lines).rstrip() + "\n")
    return REPORT_PATH


def _render_retrieval_section() -> list[str]:
    bucket = _RESULTS.get("retrieval", {})
    transcripts = bucket.get("transcripts") or {}
    overall = bucket.get("overall")

    lines = ["## Retrieval Eval", ""]
    if transcripts:
        lines.extend([
            "| Transcript | Avg Precision@5 | Queries |",
            "| --- | ---: | ---: |",
        ])
        for name, metrics in transcripts.items():
            lines.append(
                f"| {name} | {_fmt(metrics['avg_precision_at_5'])} | {metrics['query_count']} |"
            )
        lines.append("")
    else:
        lines.extend(["No retrieval metrics recorded.", ""])

    if overall:
        lines.extend([
            "### Overall",
            "",
            f"- Average Precision@5: {_fmt(overall['avg_precision_at_5'])}",
            f"- Queries: {overall['query_count']}",
            "",
        ])

    return lines


def _render_extraction_section() -> list[str]:
    bucket = _RESULTS.get("extraction", {})
    transcripts = bucket.get("transcripts") or {}
    overall = bucket.get("overall")

    lines = ["## Extraction Eval", ""]
    if transcripts:
        lines.extend([
            "| Transcript | Precision | Recall | F1 | Matched | Extracted | Expected |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ])
        for name, metrics in transcripts.items():
            lines.append(
                "| {name} | {precision} | {recall} | {f1} | {matched} | {extracted} | {expected} |".format(
                    name=name,
                    precision=_fmt(metrics["precision"]),
                    recall=_fmt(metrics["recall"]),
                    f1=_fmt(metrics["f1"]),
                    matched=metrics["true_positives"],
                    extracted=metrics["total_extracted"],
                    expected=metrics["total_expected"],
                )
            )
        lines.append("")
    else:
        lines.extend(["No extraction metrics recorded.", ""])

    if overall:
        lines.extend([
            "### Overall",
            "",
            f"- Precision: {_fmt(overall['precision'])}",
            f"- Recall: {_fmt(overall['recall'])}",
            f"- F1: {_fmt(overall['f1'])}",
            f"- Matched: {overall['true_positives']}",
            f"- Extracted: {overall['total_extracted']}",
            f"- Expected: {overall['total_expected']}",
            "",
        ])

    return lines


def _fmt(value: float) -> str:
    return f"{value:.3f}"
