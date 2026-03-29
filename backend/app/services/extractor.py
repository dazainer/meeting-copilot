import json
import logging
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError, field_validator
from sqlalchemy.orm import Session

from app.config import settings
from app.models import ActionItem

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """You are a meeting assistant. Extract action items from the text below.
Respond ONLY with a JSON array. No explanation, no prose, no markdown. Just the raw JSON array.
Each object must have exactly these 4 keys:

"assignee": string (person's name, or "Unknown" if not mentioned)
"task": string (what needs to be done, max 15 words)
"deadline": string (when, or "Not specified")
"priority": string (must be exactly one of: "high", "medium", "low")

Example of valid output:
[{{"assignee": "Alice", "task": "Update the API docs", "deadline": "Friday", "priority": "high"}}]
If there are no action items, respond with exactly: []
Text:
{chunk_text}"""

VALID_PRIORITIES = {"low", "medium", "high"}
MAX_RETRIES = 2


class ExtractedActionItem(BaseModel):
    """Normalized action item returned by the local LLM."""

    assignee: str = "unassigned"
    task: str
    deadline: str = "none"
    priority: str = "medium"

    @field_validator("assignee", mode="before")
    @classmethod
    def _normalize_assignee(cls, value: Any) -> str:
        text = _normalize_text(value, fallback="unassigned")
        if text.lower() in {"none", "null", "unknown", "n/a"}:
            return "unassigned"
        return text

    @field_validator("task", mode="before")
    @classmethod
    def _normalize_task(cls, value: Any) -> str:
        return _normalize_text(value, fallback="")

    @field_validator("task")
    @classmethod
    def _require_task(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("task cannot be empty")
        return value

    @field_validator("deadline", mode="before")
    @classmethod
    def _normalize_deadline(cls, value: Any) -> str:
        text = _normalize_text(value, fallback="none")
        if text.lower() in {"", "null", "unknown", "n/a"}:
            return "none"
        return text

    @field_validator("priority", mode="before")
    @classmethod
    def _normalize_priority(cls, value: Any) -> str:
        text = _normalize_text(value, fallback="medium").lower()
        return text if text in VALID_PRIORITIES else "medium"


def extract_action_items(
    chunks: list[dict], meeting_id, db: Session
) -> int:
    """Extract action items from chunks via Ollama LLM and store them."""
    # Group chunks into batches of 3
    batches = []
    for i in range(0, len(chunks), 3):
        batch = chunks[i : i + 3]
        batches.append(batch)

    total = 0
    for batch in batches:
        combined_text = "\n\n".join(c["content"] for c in batch)
        source_chunk_id = batch[0].get("id")

        items = _call_ollama(combined_text)
        if items is None:
            continue

        for item in items:
            normalized = _validate_action_item(item)
            if normalized is None:
                continue

            action = ActionItem(
                meeting_id=meeting_id,
                assignee=normalized.assignee,
                task=normalized.task,
                deadline=normalized.deadline,
                priority=normalized.priority,
                source_chunk_id=source_chunk_id,
            )
            db.add(action)
            total += 1

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise
    return total


def _call_ollama(text: str) -> list[dict] | None:
    """Call Ollama and parse JSON response with retries."""
    prompt = PROMPT_TEMPLATE.format(chunk_text=text)

    for attempt in range(MAX_RETRIES + 1):
        try:
            resp = httpx.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": settings.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                },
                timeout=120.0,
            )
            resp.raise_for_status()
            raw = resp.json()["response"]

            # Try to extract JSON array from the response
            items = _parse_json_array(raw)
            if items is not None:
                return items

            logger.warning("Attempt %d: could not parse JSON from Ollama response", attempt + 1)
        except httpx.ConnectError:
            logger.warning("Ollama is not reachable at %s — skipping extraction", settings.ollama_base_url)
            return None
        except (httpx.HTTPError, KeyError) as e:
            logger.warning("Attempt %d: Ollama request failed: %s", attempt + 1, e)

    logger.error("Failed to extract action items after %d attempts", MAX_RETRIES + 1)
    return None


def _parse_json_array(text: str) -> list[dict] | None:
    """Extract a JSON array from LLM output, handling common quirks."""
    # Try direct parse first
    text = text.strip()
    try:
        result = json.loads(text)
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        pass

    # Try to find array brackets in the response
    start = text.find("[")
    end = text.rfind("]")
    if start != -1 and end != -1 and end > start:
        try:
            result = json.loads(text[start : end + 1])
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass

    # Fallback: try parsing each line as an individual JSON object
    collected = []
    for line in text.split("\n"):
        line = line.strip().rstrip(",")
        if not line:
            continue
        try:
            obj = json.loads(line)
            if isinstance(obj, dict) and "task" in obj:
                obj.setdefault("assignee", "Unknown")
                obj.setdefault("deadline", "Not specified")
                obj.setdefault("priority", "medium")
                collected.append(obj)
        except json.JSONDecodeError:
            continue

    if collected:
        return collected

    return None


def _validate_action_item(item: Any) -> ExtractedActionItem | None:
    """Normalize and validate a raw LLM action item payload."""
    if not isinstance(item, dict):
        logger.warning("Skipping non-dict action item payload: %r", item)
        return None

    # Coerce priority before Pydantic sees it
    raw_priority = item.get("priority")
    if isinstance(raw_priority, str) and raw_priority.strip().lower() not in VALID_PRIORITIES:
        item["priority"] = "medium"

    try:
        return ExtractedActionItem.model_validate(item)
    except ValidationError:
        logger.warning("Skipping invalid action item payload: %r", item)
        return None


def _normalize_text(value: Any, *, fallback: str) -> str:
    """Coerce arbitrary JSON-ish values into a readable string."""
    if value is None:
        return fallback

    if isinstance(value, str):
        text = value.strip()
        return text or fallback

    if isinstance(value, list):
        parts = [_normalize_text(part, fallback="") for part in value]
        flattened = [part for part in parts if part]
        return "; ".join(flattened) or fallback

    if isinstance(value, dict):
        parts = []
        for key, inner_value in value.items():
            normalized_value = _normalize_text(inner_value, fallback="")
            if normalized_value:
                parts.append(f"{key}: {normalized_value}" if key else normalized_value)
        return "; ".join(parts) or fallback

    text = str(value).strip()
    return text or fallback
