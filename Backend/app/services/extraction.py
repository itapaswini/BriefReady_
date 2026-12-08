
import json
import logging
import re

from app.schemas.brief import ExtractedItem
from app.services.adaption_client import generate_text

logger = logging.getLogger("briefready.extraction")

MAX_ITEMS = 40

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
4. Preserve the original spelling, punctuation, and wording.
5. If you cannot quote the requirement exactly, do not extract it.
6. Do not invent requirements or infer unstated responsibilities.
7. Keep the project type exactly as stated. An app is not a website.
   A website is not a mobile app.
8. Do not convert app requirements into website requirements,
   or website requirements into mobile app requirements.
9. Extract who provides or creates each asset separately.
10. If two statements assign the same responsibility to different
    parties, preserve both statements. Do not silently resolve
    the contradiction.
11. Use Confirmed only for explicitly stated, verifiable requirements.
12. Use Unclear for subjective or incomplete requirements.
13. Terms such as modern, simple, attractive, ASAP, quickly,
    scalable, and user-friendly are generally Unclear unless
    measurable details are provided.
14. Avoid duplicate items.
15. If no requirements can be extracted, return an empty list.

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

    cleaned = response_text.strip()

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
        raise ValueError("Gemma response must be a JSON object.")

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

    prompt = EXTRACTION_PROMPT + "\n" + original_text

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

        # Never trust model-generated IDs or offsets.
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
