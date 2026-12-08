from typing import Literal

import pytest
from pydantic import ValidationError

from app.schemas.brief import (
    ClarificationAnswer,
    ExtractedItem,
    ReconcileRequest,
)
from app.services.reconciliation import reconcile_client_answers


def make_item(
    category: Literal[
        "deliverable",
        "feature",
        "constraint",
        "deadline",
        "responsibility",
    ],
    status: Literal["Confirmed", "Unclear"],
    summary: str,
    source_quote: str,
) -> ExtractedItem:
    return ExtractedItem(
        id="item-1",
        category=category,
        status=status,
        summary=summary,
        source_quote=source_quote,
    )

def test_reconciliation_preserves_original_and_answer_sources(
    monkeypatch,
):
    original_text = "We need a website."
    answer_text = "We need a 5-page website."

    original_item = make_item(
        category="deliverable",
        status="Unclear",
        summary="Website requested",
        source_quote="website",
    )

    answer_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="5-page website",
        source_quote="5-page website",
    )

    def fake_extract(text: str) -> list[ExtractedItem]:
        if text == original_text:
            return [original_item]

        if text == answer_text:
            return [answer_item]

        return []

    monkeypatch.setattr(
        "app.services.reconciliation.extract_requirements",
        fake_extract,
    )

    payload = ReconcileRequest(
        original_text=original_text,
        answers=[
            ClarificationAnswer(
                question="How many pages are required?",
                answer=answer_text,
            )
        ],
    )

    response = reconcile_client_answers(payload)

    assert response.answered_questions == 1
    assert response.revised_analysis.original_text == original_text

    original_result = next(
        item
        for item in response.revised_analysis.extracted_items
        if item.source_type == "original_request"
    )

    assert original_result.start is not None
    assert original_text[
        original_result.start:original_result.end
    ] == original_result.source_quote

    clarification_result = response.added_items[0]

    assert clarification_result.source_type == "clarification_answer"
    assert clarification_result.source_question == (
        "How many pages are required?"
    )
    assert clarification_result.status == "Confirmed"

    assert clarification_result.start is not None
    assert answer_text[
        clarification_result.start:clarification_result.end
    ] == clarification_result.source_quote

    assert any(
        item.source_type == "clarification_answer"
        and item.summary == "5-page website"
        for item in response.revised_analysis.extracted_items
    )


def test_unverified_answer_requirement_is_downgraded(
    monkeypatch,
):
    original_text = "Build a website."
    answer_text = "The website should have a contact form."

    original_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="Website",
        source_quote="website",
    )

    unverified_item = make_item(
        category="feature",
        status="Confirmed",
        summary="Stripe payment integration",
        source_quote="Stripe payment integration",
    )

    def fake_extract(text: str) -> list[ExtractedItem]:
        if text == original_text:
            return [original_item]

        return [unverified_item]

    monkeypatch.setattr(
        "app.services.reconciliation.extract_requirements",
        fake_extract,
    )

    payload = ReconcileRequest(
        original_text=original_text,
        answers=[
            ClarificationAnswer(
                question="Which payment gateway is required?",
                answer=answer_text,
            )
        ],
    )

    response = reconcile_client_answers(payload)

    added_item = response.added_items[0]

    assert added_item.status == "Unclear"
    assert added_item.start is None
    assert added_item.end is None
    assert added_item.clarification_note is not None


def test_multiple_answers_are_processed_independently(
    monkeypatch,
):
    original_text = "Build a website."

    answer_one = "It should have five pages."
    answer_two = "Launch it by March 2027."

    extracted = {
        original_text: [
            make_item(
                "deliverable",
                "Confirmed",
                "Website",
                "website",
            )
        ],
        answer_one: [
            make_item(
                "deliverable",
                "Confirmed",
                "Five-page website",
                "five pages",
            )
        ],
        answer_two: [
            make_item(
                "deadline",
                "Confirmed",
                "March 2027 deadline",
                "March 2027",
            )
        ],
    }

    calls: list[str] = []

    def fake_extract(text: str) -> list[ExtractedItem]:
        calls.append(text)
        return extracted[text]

    monkeypatch.setattr(
        "app.services.reconciliation.extract_requirements",
        fake_extract,
    )

    payload = ReconcileRequest(
        original_text=original_text,
        answers=[
            ClarificationAnswer(
                question="How many pages?",
                answer=answer_one,
            ),
            ClarificationAnswer(
                question="When is the deadline?",
                answer=answer_two,
            ),
        ],
    )

    response = reconcile_client_answers(payload)

    assert response.answered_questions == 2
    assert len(response.added_items) == 2

    assert calls == [
        original_text,
        answer_one,
        answer_two,
    ]

    assert response.added_items[0].source_question == "How many pages?"
    assert response.added_items[1].source_question == (
        "When is the deadline?"
    )


def test_blank_clarification_answer_is_rejected():
    with pytest.raises(ValidationError):
        ClarificationAnswer(
            question="How many pages?",
            answer="   ",
        )
