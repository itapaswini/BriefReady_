from typing import Literal

from app.schemas.brief import ExtractedItem
from app.services.brief_builder import (
    _classify_item_dimension,
    build_brief_response,
)


Category = Literal[
    "deliverable",
    "feature",
    "constraint",
    "deadline",
    "responsibility",
]

Status = Literal["Confirmed", "Unclear"]


def make_item(
    item_id: str,
    category: Category,
    status: Status,
    summary: str,
    quote: str,
) -> ExtractedItem:
    return ExtractedItem(
        id=item_id,
        category=category,
        status=status,
        summary=summary,
        source_quote=quote,
    )


def test_asap_never_satisfies_deadline() -> None:
    item = make_item(
        "deadline-1",
        "deadline",
        "Unclear",
        "Launch the website ASAP",
        "We want it launched ASAP.",
    )

    result = build_brief_response(
        "We want it launched ASAP.",
        [item],
    )

    assert any(
        missing.dimension == "deadline"
        for missing in result.missing_dimensions
    )


def test_page_count_without_named_pages_is_not_complete_scope() -> None:
    item = make_item(
        "scope-1",
        "deliverable",
        "Confirmed",
        "A five-page website",
        "We need exactly 5 pages.",
    )

    result = build_brief_response(
        "We need exactly 5 pages.",
        [item],
    )

    assert any(
        missing.dimension == "pages_or_scope"
        for missing in result.missing_dimensions
    )


def test_subjective_design_language_is_not_a_functional_feature() -> None:
    item = make_item(
        "design-1",
        "constraint",
        "Unclear",
        "Modern and attractive design",
        "We need a modern and attractive website.",
    )

    assert _classify_item_dimension(item) == "design_constraints"

    result = build_brief_response(
        "We need a modern and attractive website.",
        [item],
    )

    assert "design_constraints" in result.draft_brief


def test_vague_answer_does_not_create_second_active_deadline() -> None:
    original = make_item(
        "deadline-original",
        "deadline",
        "Unclear",
        "Launch date is unspecified",
        "We want it launched ASAP.",
    )

    answer = make_item(
        "deadline-answer",
        "deadline",
        "Unclear",
        "Launch date to be confirmed",
        "Launch date to be confirmed before development begins.",
    ).model_copy(
        update={
            "source_type": "clarification_answer",
            "source_question": "What is your target launch date?",
            "linked_requirement_id": "deadline-original",
        }
    )

    result = build_brief_response(
        "We want it launched ASAP.",
        [original, answer],
    )

    active_deadlines = [
        item
        for item in result.extracted_items
        if not item.resolved_by
        and not item.linked_requirement_id
        and _classify_item_dimension(item) == "deadline"
        and item.status == "Unclear"
    ]

    assert len(active_deadlines) == 1


def test_analysis_returns_auditable_score_ledger() -> None:
    item = make_item(
        "deadline-1",
        "deadline",
        "Unclear",
        "Launch date unspecified",
        "We want it launched ASAP.",
    )

    result = build_brief_response(
        "We want it launched ASAP.",
        [item],
    )

    assert result.score_ledger
    assert (
        result.initial_score
        + sum(entry.delta for entry in result.score_ledger)
        == result.ambiguity_score
    )
    