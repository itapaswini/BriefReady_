
import re
from typing import Optional

from app.schemas.brief import ExtractedItem


_SMART_QUOTE_MAP = str.maketrans({
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "-",
})


_CATEGORY_PATTERNS = {
    "deadline": re.compile(
        r"\b("
        r"deadline|due date|launch date|go live|go-live|"
        r"by \d{1,2}|before \d{1,2}|after \d{1,2}|"
        r"within \d+|in \d+ days?|weeks?|months?|"
        r"asap|immediately|urgent|"
        r"january|february|march|april|may|june|july|"
        r"august|september|october|november|december|"
        r"monday|tuesday|wednesday|thursday|friday|"
        r"saturday|sunday"
        r")\b",
        re.IGNORECASE,
    ),
    "responsibility": re.compile(
        r"\b("
        r"responsible for|responsibility|"
        r"client will provide|client provides|"
        r"we will provide|we provide|"
        r"developer will provide|"
        r"team will provide|"
        r"client supplies|"
        r"will supply|will create|"
        r"will write|will source|"
        r"will maintain|will manage|"
        r"will handle|"
        r"provided by|supplied by|"
        r"owned by"
        r")\b",
        re.IGNORECASE,
    ),
    "feature": re.compile(
        r"\b("
        r"users can|customers can|patients can|"
        r"should be able to|"
        r"allow users to|allows users to|"
        r"enable users to|"
        r"book appointments|"
        r"online booking|"
        r"payment gateway|"
        r"make payments|"
        r"sign in|log in|login|"
        r"register|search|filter|"
        r"track progress|"
        r"send notifications|"
        r"push notifications|"
        r"email notifications|"
        r"shopping cart|"
        r"checkout"
        r")\b",
        re.IGNORECASE,
    ),
    "deliverable": re.compile(
        r"\b("
        r"website|web site|web application|"
        r"web app|mobile app|application|"
        r"landing page|dashboard|"
        r"e-commerce store|online store|"
        r"platform|portal|"
        r"report|document|"
        r"five-page|5-page|"
        r"\d+-page"
        r")\b",
        re.IGNORECASE,
    ),
    "constraint": re.compile(
        r"\b("
        r"must|must not|"
        r"should not|"
        r"modern|minimal|"
        r"responsive|"
        r"mobile-friendly|"
        r"mobile friendly|"
        r"secure|"
        r"compatible with|"
        r"accessible|"
        r"fast|"
        r"simple|"
        r"intuitive|"
        r"design|"
        r"colour|color|"
        r"branding|"
        r"browser support"
        r")\b",
        re.IGNORECASE,
    ),
}


def normalize_text(value: str) -> str:
    """Normalize punctuation and whitespace for comparison."""
    cleaned = value.translate(_SMART_QUOTE_MAP)
    return re.sub(r"\s+", " ", cleaned).strip()


def find_exact_quote_offsets(
    original_text: str,
    source_quote: str,
) -> Optional[tuple[int, int]]:
    """Return source offsets when the quote exists in the original text."""
    quote = source_quote.strip()

    if not quote:
        return None

    # Exact match: offsets are directly reliable.
    idx = original_text.find(quote)

    if idx != -1:
        return idx, idx + len(quote)

    # Smart punctuation normalization preserves character positions.
    normalized_original = original_text.translate(_SMART_QUOTE_MAP)
    normalized_quote = quote.translate(_SMART_QUOTE_MAP)

    idx = normalized_original.find(normalized_quote)

    if idx != -1:
        return idx, idx + len(normalized_quote)

    return None


def _add_note(item: ExtractedItem, note: str) -> None:
    """Append a verification note without duplicating it."""
    existing = item.clarification_note or ""

    if note in existing:
        return

    item.clarification_note = (
        f"{existing} | {note}" if existing else note
    )


def _infer_clear_category(source_quote: str) -> Optional[str]:
    """
    Infer a category only when the source contains a strong,
    recognizable category signal.

    Ambiguous quotes return None and are not reclassified.
    """
    matches = [
        category
        for category, pattern in _CATEGORY_PATTERNS.items()
        if pattern.search(source_quote)
    ]

    # A quote can legitimately contain multiple requirement types.
    # Do not guess when the evidence is ambiguous.
    if len(matches) != 1:
        return None

    return matches[0]


def _verify_category_consistency(
    item: ExtractedItem,
) -> ExtractedItem:
    """Flag clear category mismatches without silently reclassifying."""
    inferred_category = _infer_clear_category(item.source_quote)

    if inferred_category is None:
        return item

    if inferred_category != item.category:
        item.status = "Unclear"

        _add_note(
            item,
            (
                f"Category review required: the source quote strongly "
                f"suggests '{inferred_category}', but the extracted "
                f"category is '{item.category}'."
            ),
        )

    return item


def verify_extracted_item(
    item: ExtractedItem,
    original_text: str,
) -> ExtractedItem:
    """
    Verify source evidence and category consistency.

    Unverifiable evidence cannot remain Confirmed.
    Clear category mismatches are flagged for clarification.
    """
    verified = item.model_copy(deep=True)

    # Clarification answers have a different evidence source.
    # Their source quotes must not be checked against the original request.
    if verified.source_type == "clarification_answer":
        return verified

    offsets = find_exact_quote_offsets(
        original_text,
        verified.source_quote,
    )

    if offsets is None:
        verified.start = None
        verified.end = None

        if verified.status == "Confirmed":
            verified.status = "Unclear"

            _add_note(
                verified,
                (
                    "Exact source quote could not be verified; "
                    "downgraded to Unclear pending clarification."
                ),
            )
        elif not verified.clarification_note:
            _add_note(
                verified,
                (
                    "Exact quote span not found in original request; "
                    "verify with client."
                ),
            )

        return verified

    verified.start, verified.end = offsets

    verified = _verify_category_consistency(verified)

    return verified


def verify_extracted_items(
    items: list[ExtractedItem],
    original_text: str,
) -> list[ExtractedItem]:
    """Run deterministic verification across extracted requirements."""
    return [
        verify_extracted_item(item, original_text)
        for item in items
    ]
