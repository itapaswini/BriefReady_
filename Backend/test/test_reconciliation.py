
from typing import Literal

import pytest
from pydantic import ValidationError

from app.schemas.brief import ExtractedItem, ReconcileRequest
from app.services import reconciliation
from app.services.reconciliation import (
    _flag_ownership_conflicts,
    _flag_project_type_mismatch,
    _question_addresses_item,
    reconcile_client_answers,
)


Category = Literal[
    "deliverable",
    "feature",
    "constraint",
    "deadline",
    "responsibility",
]

Status = Literal["Confirmed", "Unclear"]

SourceType = Literal[
    "original_request",
    "clarification_answer",
]


def make_item(
    item_id: str = "item-1",
    category: Category = "deliverable",
    status: Status = "Unclear",
    summary: str = "Test requirement",
    source_quote: str = "website",
    source_type: SourceType = "original_request",
) -> ExtractedItem:
    return ExtractedItem(
        id=item_id,
        category=category,
        status=status,
        summary=summary,
        source_quote=source_quote,
        source_type=source_type,
    )


def make_payload(original_text, answers):
    return ReconcileRequest(
        original_text=original_text,
        answers=answers,
    )


def test_reconciliation_preserves_original_and_answer_sources(monkeypatch):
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

    def fake_extract(text):
        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_text:
            return [answer_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "How many pages should the website have?",
                "answer": answer_text,
            }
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

    clarification_result = next(
        item
        for item in response.added_items
        if item.source_type == "clarification_answer"
    )

    assert original_result.status == "Confirmed"
    assert original_result.resolved_by == clarification_result.id

    assert original_result.clarification_note is not None
    assert "Resolved by client clarification" in (
        original_result.clarification_note
    )

    assert original_result.source_quote == "website"
    assert original_result.start is not None
    assert original_result.end is not None
    assert original_result.start == original_text.index("website")
    assert original_result.end == (
        original_result.start + len("website")
    )

    assert clarification_result.source_quote == "5-page website"
    assert clarification_result.source_question == (
        "How many pages should the website have?"
    )

    assert clarification_result.start is not None
    assert clarification_result.end is not None
    assert clarification_result.start == answer_text.index(
        "5-page website"
    )
    assert clarification_result.end == (
        clarification_result.start + len("5-page website")
    )

    assert any(
        item.summary == "5-page website"
        for item in response.revised_analysis.extracted_items
    )


def test_unverified_answer_requirement_is_downgraded(monkeypatch):
    original_text = "Build a website."
    answer_text = "The website should have a contact form."

    original_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="Website",
        source_quote="website",
    )

    unsupported_item = make_item(
        category="feature",
        status="Confirmed",
        summary="Stripe payment integration",
        source_quote="Stripe payment integration",
    )

    def fake_extract(text):
        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_text:
            return [unsupported_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "What features are required?",
                "answer": answer_text,
            }
        ],
    )

    response = reconcile_client_answers(payload)

    result = response.added_items[0]

    assert result.status == "Unclear"
    assert result.start is None
    assert result.end is None
    assert result.clarification_note is not None


def test_multiple_answers_are_processed_independently(monkeypatch):
    original_text = "Build a website."
    answer_one = "It should have five pages."
    answer_two = "Launch it by March 2027."

    original_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="Website",
        source_quote="website",
    )

    page_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="Five-page website",
        source_quote="five pages",
    )

    deadline_item = make_item(
        category="deadline",
        status="Confirmed",
        summary="Launch by March 2027",
        source_quote="March 2027",
    )

    calls = []

    def fake_extract(text):
        calls.append(text)

        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_one:
            return [page_item.model_copy(deep=True)]
        if text == answer_two:
            return [deadline_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "How many pages are required?",
                "answer": answer_one,
            },
            {
                "question": "What is the launch deadline?",
                "answer": answer_two,
            },
        ],
    )

    response = reconcile_client_answers(payload)

    assert calls == [
        original_text,
        answer_one,
        answer_two,
    ]

    assert response.answered_questions == 2
    assert len(response.added_items) == 2

    assert response.added_items[0].source_question == (
        "How many pages are required?"
    )
    assert response.added_items[1].source_question == (
        "What is the launch deadline?"
    )


def test_blank_clarification_answer_is_rejected():
    with pytest.raises(ValidationError):
        make_payload(
            "Build a website.",
            [
                {
                    "question": "What pages are required?",
                    "answer": "   ",
                }
            ],
        )


def test_project_type_conflict_is_flagged():
    original_item = make_item(
        item_id="original-1",
        category="deliverable",
        status="Confirmed",
        summary="Website",
        source_quote="website",
        source_type="original_request",
    )

    answer_item = make_item(
        item_id="answer-1",
        category="deliverable",
        status="Confirmed",
        summary="Mobile app",
        source_quote="mobile app",
        source_type="clarification_answer",
    )

    results = _flag_project_type_mismatch(
        [original_item, answer_item],
        "We need a website.",
    )

    flagged_answer = results[1]

    assert flagged_answer.status == "Unclear"
    assert flagged_answer.clarification_note is not None
    assert "Project-type conflict" in (
        flagged_answer.clarification_note
    )


def test_conflicting_asset_ownership_is_flagged():
    client_item = make_item(
        item_id="client-1",
        category="constraint",
        status="Confirmed",
        summary="Client provides images",
        source_quote="We will provide images",
        source_type="original_request",
    )

    team_item = make_item(
        item_id="team-1",
        category="constraint",
        status="Confirmed",
        summary="Development team provides images",
        source_quote="Development team will provide images",
        source_type="clarification_answer",
    )

    results = _flag_ownership_conflicts(
        [client_item, team_item]
    )

    assert results[0].status == "Unclear"
    assert results[1].status == "Unclear"

    assert results[0].clarification_note is not None
    assert results[1].clarification_note is not None

    assert "Conflicting ownership" in (
        results[0].clarification_note
    )
    assert "Conflicting ownership" in (
        results[1].clarification_note
    )


def test_question_matches_requirement_dimension():
    page_item = make_item(
        category="deliverable",
        summary="Website pages",
        source_quote="website",
    )

    deadline_item = make_item(
        category="deadline",
        summary="Launch timeline",
        source_quote="ASAP",
    )

    assert _question_addresses_item(
        "How many pages should the website include?",
        page_item,
    )

    assert _question_addresses_item(
        "What is the expected launch timeline?",
        deadline_item,
    )

    assert not _question_addresses_item(
        "Who will provide the images?",
        deadline_item,
    )


def test_update_operation_updates_summary_and_preserves_original_quote(
    monkeypatch,
):
    original_text = "We need a website."
    answer_text = "The website must contain exactly five pages."

    original_item = make_item(
        item_id="website-1",
        category="deliverable",
        status="Confirmed",
        summary="Website requested",
        source_quote="website",
    )

    answer_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="Website with exactly five pages",
        source_quote="exactly five pages",
    )

    def fake_extract(text):
        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_text:
            return [answer_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "How many pages should the website have?",
                "answer": answer_text,
                "requirement_id": "website-1",
                "operation": "UPDATE",
            }
        ],
    )

    response = reconcile_client_answers(payload)

    updated = next(
        item
        for item in response.revised_analysis.extracted_items
        if item.id == "website-1"
    )

    assert updated.summary == "Website with exactly five pages"
    assert updated.source_quote == "website"
    assert updated.status == "Confirmed"
    assert updated.resolved_by == "clarification-1-1"
    assert "exactly five pages" in updated.answer_evidence


def test_add_operation_does_not_resolve_original_requirement(
    monkeypatch,
):
    original_text = "We need a website."
    answer_text = "The website should include online payments."

    original_item = make_item(
        item_id="website-1",
        category="deliverable",
        status="Unclear",
        summary="Website requested",
        source_quote="website",
    )

    answer_item = make_item(
        category="feature",
        status="Confirmed",
        summary="Online payment feature",
        source_quote="online payments",
    )

    def fake_extract(text):
        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_text:
            return [answer_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "What additional feature is required?",
                "answer": answer_text,
                "requirement_id": "website-1",
                "operation": "ADD",
            }
        ],
    )

    response = reconcile_client_answers(payload)

    original_result = next(
        item
        for item in response.revised_analysis.extracted_items
        if item.id == "website-1"
    )

    added_result = next(
        item
        for item in response.added_items
        if item.source_type == "clarification_answer"
    )

    assert original_result.status == "Unclear"
    assert original_result.resolved_by is None
    assert added_result.summary == "Online payment feature"
    assert added_result.linked_requirement_id is None


def test_resolve_with_wrong_requirement_id_does_not_resolve_another_item(
    monkeypatch,
):
    original_text = "We need a website."
    answer_text = "The website should have five pages."

    original_item = make_item(
        item_id="website-1",
        category="deliverable",
        status="Unclear",
        summary="Website requested",
        source_quote="website",
    )

    answer_item = make_item(
        category="deliverable",
        status="Confirmed",
        summary="Five-page website",
        source_quote="five pages",
    )

    def fake_extract(text):
        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_text:
            return [answer_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "How many pages should the website have?",
                "answer": answer_text,
                "requirement_id": "different-requirement",
                "operation": "RESOLVE",
            }
        ],
    )

    response = reconcile_client_answers(payload)

    original_result = next(
        item
        for item in response.revised_analysis.extracted_items
        if item.id == "website-1"
    )

    assert original_result.status == "Unclear"
    assert original_result.resolved_by is None


def test_update_ownership_replaces_historical_assignment(monkeypatch):
    original_text = "The client will provide images for the website."
    answer_text = "The development team will provide images instead."

    original_item = make_item(
        item_id="images-1",
        category="responsibility",
        status="Confirmed",
        summary="Client will provide images",
        source_quote="client will provide images",
    )

    answer_item = make_item(
        category="responsibility",
        status="Confirmed",
        summary="Development team will provide images",
        source_quote="development team will provide images",
    )

    def fake_extract(text):
        if text == original_text:
            return [original_item.model_copy(deep=True)]
        if text == answer_text:
            return [answer_item.model_copy(deep=True)]
        return []

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        fake_extract,
    )

    payload = make_payload(
        original_text,
        [
            {
                "question": "Who will provide the images?",
                "answer": answer_text,
                "requirement_id": "images-1",
                "operation": "UPDATE",
            }
        ],
    )

    response = reconcile_client_answers(payload)

    updated = next(
        item
        for item in response.revised_analysis.extracted_items
        if item.id == "images-1"
    )

    clarification = next(
        item
        for item in response.added_items
        if item.source_type == "clarification_answer"
    )

    assert updated.status == "Confirmed"
    assert updated.summary == "Development team will provide images"
    assert updated.source_quote == "client will provide images"
    assert updated.resolved_by == "clarification-1-1"

    assert clarification.status == "Confirmed"
    assert clarification.linked_requirement_id == "images-1"

    assert "Conflicting ownership" not in (
        updated.clarification_note or ""
    )
    assert "Conflicting ownership" not in (
        clarification.clarification_note or ""
    )


def test_responsive_design_does_not_resolve_attractive_interface():
    original = make_item(
        category="constraint",
        summary="Attractive interface",
        source_quote="attractive interface",
    )

    candidate = make_item(
        category="constraint",
        status="Confirmed",
        summary="Responsive design",
        source_quote="responsive design",
        source_type="clarification_answer",
    )

    assert not reconciliation._candidate_matches_original_requirement(
        candidate,
        original,
        "design_constraints",
        "design_constraints",
    )


def test_brand_guidelines_can_resolve_design_direction():
    original = make_item(
        category="constraint",
        summary="Simple design",
        source_quote="simple design",
    )

    candidate = make_item(
        category="constraint",
        status="Confirmed",
        summary="Brand guidelines specify colors and typography",
        source_quote="brand guidelines specify colors and typography",
        source_type="clarification_answer",
    )

    assert reconciliation._candidate_matches_original_requirement(
        candidate,
        original,
        "design_constraints",
        "design_constraints",
    )


def test_stock_images_do_not_resolve_written_copy_ownership():
    original = make_item(
        category="responsibility",
        summary="Ownership of written copy and images",
        source_quote="copy and images",
    )

    candidate = make_item(
        category="responsibility",
        status="Confirmed",
        summary="Development team provides licensed images",
        source_quote="licensed images",
        source_type="clarification_answer",
    )

    assert not reconciliation._candidate_matches_original_requirement(
        candidate,
        original,
        "content_ownership",
        "content_ownership",
    )


def test_testing_is_not_accepted_as_a_core_feature():
    original = make_item(
        category="feature",
        summary="Core app features",
        source_quote="features",
    )

    candidate = make_item(
        category="feature",
        status="Confirmed",
        summary="Project must be tested",
        source_quote="tested",
        source_type="clarification_answer",
    )

    assert not reconciliation._candidate_matches_original_requirement(
        candidate,
        original,
        "core_features",
        "core_features",
    )


def test_testing_answer_is_classified_as_constraint(monkeypatch):
    testing_item = make_item(
        category="feature",
        status="Confirmed",
        summary="Project must be tested",
        source_quote="tested",
    )

    monkeypatch.setattr(
        reconciliation,
        "extract_requirements",
        lambda text: [testing_item.model_copy(deep=True)],
    )

    monkeypatch.setattr(
        reconciliation,
        "verify_extracted_items",
        lambda items, text: items,
    )

    monkeypatch.setattr(
        reconciliation,
        "enforce_vague_term_rules",
        lambda items: items,
    )

    results = reconciliation._verify_answer_items(
        answer_text="The project must be tested.",
        question="What acceptance criteria are required?",
        answer_index=1,
    )

    assert len(results) == 1
    assert results[0].category == "constraint"
    assert results[0].source_type == "clarification_answer"
