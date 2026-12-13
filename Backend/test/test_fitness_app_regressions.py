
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


def test_mobile_fitness_app_without_platform_scope_is_incomplete() -> None:
    original_text = "We need a mobile fitness app."

    item = make_item(
        "fa-scope-1",
        "deliverable",
        "Confirmed",
        "Mobile fitness app",
        "mobile fitness app",
    )

    result = build_brief_response(original_text, [item])

    assert any(
        missing.dimension == "pages_or_scope"
        for missing in result.missing_dimensions
    )


def test_progress_tracking_is_a_functional_feature() -> None:
    item = make_item(
        "fa-feature-1",
        "feature",
        "Confirmed",
        "Progress tracking",
        "progress tracking",
    )

    assert _classify_item_dimension(item) == "core_features"


def test_notifications_are_a_functional_feature() -> None:
    item = make_item(
        "fa-feature-2",
        "feature",
        "Confirmed",
        "Push and email notifications",
        "push/email notifications",
    )

    assert _classify_item_dimension(item) == "core_features"


def test_subjective_design_language_is_not_a_functional_feature() -> None:
    item = make_item(
        "fa-design-1",
        "constraint",
        "Unclear",
        "Modern interface",
        "modern interface",
    )

    assert _classify_item_dimension(item) == "design_constraints"

    result = build_brief_response(
        "We want a modern interface.",
        [item],
    )

    assert "design_constraints" in result.draft_brief


def test_missing_workout_content_ownership_is_reported() -> None:
    original_text = (
        "We need a mobile fitness app with progress tracking."
    )

    items = [
        make_item(
            "fa-deliverable-1",
            "deliverable",
            "Confirmed",
            "Mobile fitness app",
            "mobile fitness app",
        ),
        make_item(
            "fa-feature-1",
            "feature",
            "Confirmed",
            "Progress tracking",
            "progress tracking",
        ),
    ]

    result = build_brief_response(original_text, items)

    assert any(
        missing.dimension == "content_ownership"
        for missing in result.missing_dimensions
    )


def test_asap_never_satisfies_fitness_app_deadline() -> None:
    original_text = (
        "We need a fitness app launched ASAP."
    )

    item = make_item(
        "fa-deadline-1",
        "deadline",
        "Unclear",
        "Launch timeline is vague",
        "launched ASAP",
    )

    result = build_brief_response(original_text, [item])

    assert any(
        missing.dimension == "deadline"
        for missing in result.missing_dimensions
    )


def test_vague_fitness_app_answer_does_not_create_second_deadline() -> None:
    original = make_item(
        "fa-deadline-original",
        "deadline",
        "Unclear",
        "Launch date is unspecified",
        "launched ASAP",
    )

    answer = make_item(
        "fa-deadline-answer",
        "deadline",
        "Unclear",
        "Launch date remains unconfirmed",
        "We will decide the launch date later.",
    ).model_copy(
        update={
            "source_type": "clarification_answer",
            "source_question": "What is your target launch date?",
            "linked_requirement_id": "fa-deadline-original",
        }
    )

    result = build_brief_response(
        "We need a fitness app launched ASAP.",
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


def test_fitness_app_analysis_returns_auditable_score_ledger() -> None:
    original_text = (
        "We need a fitness app launched ASAP."
    )

    item = make_item(
        "fa-deadline-1",
        "deadline",
        "Unclear",
        "Launch date is unspecified",
        "launched ASAP",
    )

    result = build_brief_response(original_text, [item])

    assert result.score_ledger
    assert (
        result.initial_score
        + sum(entry.delta for entry in result.score_ledger)
        == result.ambiguity_score
    )
