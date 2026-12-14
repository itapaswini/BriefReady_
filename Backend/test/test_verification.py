from app.samples import SAMPLES
from app.schemas.brief import ExtractedItem
from app.services.verification import (
    find_exact_quote_offsets,
    verify_extracted_item,
    verify_extracted_items,
)


def test_exact_quote_sets_accurate_offsets() -> None:
    text = "Hi, we need a 5-page website for our dental clinic launched ASAP."
    item = ExtractedItem(
        id="item-1",
        category="deliverable",
        status="Confirmed",
        summary="5-page website",
        source_quote="5-page website",
    )

    verified = verify_extracted_item(item, text)

    assert verified.status == "Confirmed"
    assert verified.start == 14
    assert verified.end == 28
    assert text[verified.start : verified.end] == "5-page website"


def test_smart_quotes_and_dashes_normalize_cleanly() -> None:
    text = "Client wants a \u201cmodern\u201d layout \u2014 no templates."
    item = ExtractedItem(
        id="item-2",
        category="constraint",
        status="Unclear",
        summary="Modern layout preference",
        source_quote='"modern" layout - no templates',
        clarification_note="Subjective styling term.",
    )

    verified = verify_extracted_item(item, text)

    assert verified.status == "Unclear"
    assert verified.start is not None
    assert verified.end is not None
    assert verified.end - verified.start == len(item.source_quote)


def test_unverified_confirmed_item_downgrades_to_unclear() -> None:
    text = "We need a basic landing page with a contact form."
    item = ExtractedItem(
        id="item-3",
        category="feature",
        status="Confirmed",
        summary="Stripe payment gateway integration",
        source_quote="Stripe payment gateway",
    )

    verified = verify_extracted_item(item, text)

    assert verified.status == "Unclear"
    assert verified.start is None
    assert verified.end is None
    assert verified.clarification_note is not None
    assert "downgraded to Unclear" in verified.clarification_note


def test_unverified_unclear_item_gets_default_note() -> None:
    text = "Build an app for tracking daily habits."
    item = ExtractedItem(
        id="item-4",
        category="deadline",
        status="Unclear",
        summary="Launch next month",
        source_quote="next month",
    )

    verified = verify_extracted_item(item, text)

    assert verified.status == "Unclear"
    assert verified.start is None
    assert verified.end is None
    assert verified.clarification_note is not None


def test_batch_verification_and_sample_quotes() -> None:
    for sample in SAMPLES.values():
        verified_items = verify_extracted_items(
            sample.extracted_items,
            sample.original_text,
        )
        for item in verified_items:
            assert item.start is not None
            assert item.end is not None
            assert (
                sample.original_text[item.start : item.end]
                == item.source_quote
            )
            
