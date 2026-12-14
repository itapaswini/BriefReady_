
import json
import logging
import re

from app.schemas.brief import ExtractedItem
from app.services.adaption_client import generate_text

logger = logging.getLogger("briefready.extraction")

MAX_ITEMS = 40
MAX_INPUT_LENGTH = 8000

EXTRACTION_PROMPT = """
You are the requirement extraction engine for BriefReady.

Extract explicitly stated project requirements from the client's request.

Extract these categories:
- deliverable: websites, applications, pages, documents, and other outputs
- feature: functionality and user-facing capabilities
- constraint: technical, design, budget, or other restrictions
- deadline: dates, timelines, and delivery milestones
- responsibility: who provides content, assets, or other resources

STRICT EVIDENCE RULES:

1. Every source_quote MUST be one continuous, exact substring
   copied from the original request.
2. Never use ellipses, summaries, paraphrases, or corrected wording
   inside source_quote.
3. Never combine separate sentences into one source_quote.
4. Preserve original spelling, punctuation, and wording.
5. If you cannot quote the requirement exactly, do not extract it.
6. Do not invent requirements or infer unstated responsibilities.
7. Keep the project type exactly as stated.
8. Do not convert website requirements into app requirements
   or app requirements into website requirements.
9. Extract separate responsibilities separately.
10. Preserve contradictory responsibility statements.
11. Use Confirmed only for explicitly stated, verifiable requirements.
12. Use Unclear for subjective or incomplete requirements.
13. Terms such as modern, simple, attractive, ASAP, quickly,
    scalable, and user-friendly are generally Unclear unless
    measurable details are provided.
14. Do not extract isolated fragments that add no independent
    project requirement.
15. Avoid duplicate requirements.
16. Do not infer missing pages, features, dates, or responsibilities.
17. If no requirements can be extracted, return an empty list.

Return ONLY valid JSON.

Use exactly this structure:

{
  "items": [
    {
      "id": "item-1",
      "category": "deliverable",
      "status": "Confirmed",
      "summary": "A concise description",
      "source_quote": "An exact continuous quotation",
      "clarification_note": null
    }
  ]
}

Allowed category values:
deliverable, feature, constraint, deadline, responsibility

Allowed status values:
Confirmed, Unclear

Original client request:
"""


def _extract_json(response_text: str) -> dict:
    """Parse JSON returned by the model."""

    if not isinstance(response_text, str) or not response_text.strip():
        raise ValueError("Adaption returned an empty extraction response.")

    cleaned = response_text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s*```$" , "", cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Adaption returned invalid JSON. Extraction could not be parsed."
        ) from exc

    if not isinstance(result, dict):
        raise ValueError("Extraction response must be a JSON object.")

    return result


def _normalise_for_duplicate_check(value: str) -> str:
    """Normalize text for deterministic duplicate detection."""

    return re.sub(r"\s+", " ", value).strip().casefold()


def _is_exact_source_quote(
    source_quote: str,
    original_text: str,
) -> bool:
    """Accept only quotations that occur exactly in the original request."""

    if not source_quote or not source_quote.strip():
        return False

    return source_quote in original_text


def _is_duplicate(
    item: ExtractedItem,
    seen: set[tuple[str, str]],
) -> bool:
    """Check whether an equivalent requirement has already been extracted."""

    category = item.category
    quote = _normalise_for_duplicate_check(item.source_quote)

    key = (category, quote)

    if key in seen:
        return True

    seen.add(key)
    return False


def extract_requirements(
    original_text: str,
) -> list[ExtractedItem]:
    """Extract and validate structured requirements from a client request."""

    if not isinstance(original_text, str) or not original_text.strip():
        raise ValueError("Client request cannot be empty.")

    if len(original_text) > MAX_INPUT_LENGTH:
        raise ValueError(
            f"Client request exceeds the {MAX_INPUT_LENGTH}-character limit."
        )

    prompt = EXTRACTION_PROMPT + "\n" + original_text

    response_text = generate_text(
        prompt=prompt,
        max_output_tokens=1200,
    )

    result = _extract_json(response_text)
    raw_items = result.get("items")

    if not isinstance(raw_items, list):
        raise ValueError(
            "Extraction response must contain an 'items' list."
        )

    if len(raw_items) > MAX_ITEMS:
        raise ValueError(
            f"Extraction returned too many items. Maximum allowed: {MAX_ITEMS}."
        )

    extracted_items: list[ExtractedItem] = []
    seen: set[tuple[str, str]] = set()

    rejected_quotes = 0
    rejected_duplicates = 0
    rejected_invalid = 0

    for index, raw_item in enumerate(raw_items, start=1):

        if not isinstance(raw_item, dict):
            rejected_invalid += 1
            logger.warning(
                "extraction_item_rejected position=%d reason=not_object",
                index,
            )
            continue

        raw_item = dict(raw_item)

        source_quote = raw_item.get("source_quote")

        if not isinstance(source_quote, str):
            rejected_quotes += 1
            logger.warning(
                "extraction_item_rejected position=%d reason=invalid_quote_type",
                index,
            )
            continue

        if not _is_exact_source_quote(source_quote, original_text):
            rejected_quotes += 1
            logger.warning(
                "extraction_item_rejected position=%d reason=quote_not_in_source",
                index,
            )
            continue

        # Never trust model-generated IDs or offsets.
        raw_item["id"] = f"item-{index}"
        raw_item["start"] = None
        raw_item["end"] = None

        try:
            item = ExtractedItem.model_validate(raw_item)
        except Exception:
            rejected_invalid += 1
            logger.warning(
                "extraction_item_rejected position=%d reason=schema_validation",
                index,
            )
            continue

        if not item.summary.strip():
            rejected_invalid += 1
            continue

        if not item.source_quote.strip():
            rejected_quotes += 1
            continue

        if _is_duplicate(item, seen):
            rejected_duplicates += 1
            continue

        extracted_items.append(item)

    logger.info(
        "extraction_completed input_chars=%d extracted_items=%d "
        "rejected_quotes=%d rejected_duplicates=%d rejected_invalid=%d",
        len(original_text),
        len(extracted_items),
        rejected_quotes,
        rejected_duplicates,
        rejected_invalid,
    )

    return extracted_items
