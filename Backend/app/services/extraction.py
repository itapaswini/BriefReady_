
import json
import logging
import re

from app.schemas.brief import ExtractedItem
from app.services.adaption_client import generate_text

logger = logging.getLogger("briefready.extraction")

MAX_ITEMS = 40

EXTRACTION_PROMPT = """
You are the requirement extraction engine for BriefReady.

Your task is to extract explicitly stated project requirements
from the client's original request.

Extract these categories:
- deliverable: websites, applications, pages, documents, and other outputs
- feature: functionality and user-facing capabilities
- constraint: technical, design, budget, or other restrictions
- deadline: dates, timelines, and delivery milestones
- responsibility: who provides content, assets, or other resources

IMPORTANT RULES:

1. Extract only information explicitly stated in the request.
2. Never invent requirements, dates, features, or responsibilities.
3. Every extracted item MUST contain an exact quotation copied
   from the original request.
4. Do not paraphrase or correct the source quotation.
5. Use "Confirmed" only when the requirement is explicitly stated.
6. Use "Unclear" when the wording is vague, subjective,
   incomplete, or needs clarification.
7. Terms such as modern, simple, attractive, ASAP, quickly,
   scalable, and user-friendly are generally Unclear unless
   the request provides measurable clarification.
8. Do not treat assumptions as confirmed requirements.
9. Avoid duplicate items.
10. If no requirements can be extracted, return an empty list.

Return ONLY valid JSON. Do not include Markdown fences,
explanations, or text outside the JSON.

Use exactly this structure:

{
  "items": [
    {
      "id": "item-1",
      "category": "deliverable",
      "status": "Confirmed",
      "summary": "A concise description",
      "source_quote": "An exact quotation from the request",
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

    cleaned = response_text.strip()

    # Remove optional Markdown code fences.
    cleaned = re.sub(
        r"^```(?:json)?\s*",
        "",
        cleaned,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        result = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Gemma returned invalid JSON. Extraction could not be parsed."
        ) from exc

    if not isinstance(result, dict):
        raise ValueError(
            "Gemma response must be a JSON object."
        )

    return result


def extract_requirements(
    original_text: str,
) -> list[ExtractedItem]:
    """Extract structured requirements from a client request."""

    if not original_text or not original_text.strip():
        raise ValueError("Client request cannot be empty.")

    if len(original_text) > 8000:
        raise ValueError(
            "Client request exceeds the 8000-character limit."
        )

    prompt = (
        EXTRACTION_PROMPT
        + "\n"
        + original_text
    )

    response_text = generate_text(
        prompt=prompt,
        max_output_tokens=1200,
    )

    result = _extract_json(response_text)

    raw_items = result.get("items")

    if not isinstance(raw_items, list):
        raise ValueError(
            "Gemma response must contain an 'items' list."
        )

    if len(raw_items) > MAX_ITEMS:
        raise ValueError(
            f"Gemma returned too many items. Maximum allowed: {MAX_ITEMS}."
        )

    extracted_items: list[ExtractedItem] = []

    for index, raw_item in enumerate(raw_items, start=1):
        if not isinstance(raw_item, dict):
            raise ValueError(
                f"Extracted item {index} is not a JSON object."
            )

        # Do not trust model-generated offsets.
        raw_item = dict(raw_item)
        raw_item["id"] = f"item-{index}"
        raw_item["start"] = None
        raw_item["end"] = None

        try:
            item = ExtractedItem.model_validate(raw_item)
        except Exception as exc:
            raise ValueError(
                f"Gemma returned an invalid extracted item at position {index}."
            ) from exc

        if not item.summary.strip():
            raise ValueError(
                f"Extracted item {index} has an empty summary."
            )

        if not item.source_quote.strip():
            raise ValueError(
                f"Extracted item {index} has an empty source quotation."
            )

        extracted_items.append(item)

    logger.info(
        "extraction_completed input_chars=%d extracted_items=%d",
        len(original_text),
        len(extracted_items),
    )

    return extracted_items
