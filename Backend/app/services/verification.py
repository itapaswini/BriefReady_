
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


def normalize_text(value: str) -> str:
    """Normalize smart quotes/dashes and whitespace for comparison."""
    cleaned = value.translate(_SMART_QUOTE_MAP)
    return re.sub(r"\s+", " ", cleaned).strip()


def find_exact_quote_offsets(
    original_text: str,
    source_quote: str,
) -> Optional[tuple[int, int]]:
    """Return exact source offsets, or None if no exact span exists."""
    quote = source_quote.strip()

    if not quote:
        return None

    idx = original_text.find(quote)

    if idx != -1:
        return idx, idx + len(quote)

    # Smart-quote/dash normalization preserves character positions.
    norm_original = original_text.translate(_SMART_QUOTE_MAP)
    norm_quote = quote.translate(_SMART_QUOTE_MAP)

    norm_idx = norm_original.find(norm_quote)

    if norm_idx != -1:
        return norm_idx, norm_idx + len(norm_quote)

    return None


def verify_extracted_item(
    item: ExtractedItem,
    original_text: str,
) -> ExtractedItem:
    """Verify source evidence and downgrade unverified Confirmed items."""
    verified = item.model_copy(deep=True)

    offsets = find_exact_quote_offsets(
        original_text,
        verified.source_quote,
    )

    if offsets is not None:
        verified.start, verified.end = offsets
        return verified

    verified.start = None
    verified.end = None

    if verified.status == "Confirmed":
        verified.status = "Unclear"

        note = (
            "Exact source quote could not be verified; "
            "downgraded to Unclear pending clarification."
        )

        verified.clarification_note = (
            f"{verified.clarification_note} | {note}"
            if verified.clarification_note
            else note
        )

    elif not verified.clarification_note:
        verified.clarification_note = (
            "Exact quote span not found in original request; "
            "verify with client."
        )

    return verified


def verify_extracted_items(
    items: list[ExtractedItem],
    original_text: str,
) -> list[ExtractedItem]:
    """Run deterministic verification across all extracted items."""
    return [
        verify_extracted_item(item, original_text)
        for item in items
    ]
