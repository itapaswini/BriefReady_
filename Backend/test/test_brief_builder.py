
from typing import Literal, Optional

from app.schemas.brief import ExtractedItem
from app.services.brief_builder import (
    _classify_item_dimension,
    _dimension_is_satisfied,
    _has_relevant_override,
    build_brief_response,
    enforce_vague_term_rules,
)


def make_item(
    quote: str,
    summary: Optional[str] = None,
    category: Literal[
        "deliverable",
        "feature",
        "constraint",
        "deadline",
        "responsibility",
    ] = "feature",
    status: Literal["Confirmed", "Unclear"] = "Confirmed",
):
    return ExtractedItem(
        id="test-1",
        category=category,
        status=status,
        summary=summary or quote,
        source_quote=quote,
    )


def test_multiple_vague_terms_are_downgraded():
    item = make_item("Build a quick and modern website.")

    result = enforce_vague_term_rules([item])

    assert result[0].status == "Unclear"
    assert result[0].clarification_note is not None
    assert "quick" in result[0].clarification_note.lower()
    assert "modern" in result[0].clarification_note.lower()


def test_simple_with_explicit_screen_limit_is_allowed():
    assert _has_relevant_override(
        "simple",
        "Build a simple app with only 3 screens",
    )


def test_simple_with_page_count_is_allowed():
    assert _has_relevant_override(
        "simple",
        "Build a simple 3-page website",
    )


def test_modern_is_not_overridden_by_page_count():
    assert not _has_relevant_override(
        "modern",
        "Build a modern 5-page website",
    )


def test_unbounded_website_does_not_satisfy_scope():
    item = make_item("website", category="deliverable")

    assert not _dimension_is_satisfied("pages_or_scope", [item])


def test_page_count_without_named_pages_does_not_satisfy_scope():
    item = make_item("5-page website", category="deliverable")

    assert not _dimension_is_satisfied("pages_or_scope", [item])


def test_feature_satisfies_core_features():
    item = make_item(
        "Online appointment booking",
        category="feature",
    )

    assert _dimension_is_satisfied("core_features", [item])


def test_generic_responsibility_does_not_satisfy_content_ownership():
    item = make_item(
        "Responsible for project coordination",
        category="responsibility",
    )

    assert not _dimension_is_satisfied("content_ownership", [item])


def test_logo_readiness_alone_does_not_satisfy_content_ownership():
    item = make_item(
        "We have our logo ready",
        category="responsibility",
    )

    assert not _dimension_is_satisfied("content_ownership", [item])


def test_may_does_not_count_as_a_concrete_deadline():
    item = make_item(
        "We may build a website",
        category="deadline",
    )

    assert not _dimension_is_satisfied("deadline", [item])


def test_explicit_date_satisfies_deadline():
    item = make_item(
        "Launch by 20 December 2026",
        category="deadline",
    )

    assert _dimension_is_satisfied("deadline", [item])


def test_quick_feature_is_not_automatically_a_deadline():
    item = make_item(
        "Quick appointment booking",
        category="feature",
    )

    assert _classify_item_dimension(item) == "core_features"


def test_acceptance_criteria_satisfies_definition_of_done():
    item = make_item(
        "Acceptance criteria: all tests pass",
        category="constraint",
    )

    assert _dimension_is_satisfied("definition_of_done", [item])


def test_empty_items_produce_all_missing_dimensions():
    response = build_brief_response(
        original_text="Build a website.",
        verified_items=[],
    )

    assert len(response.missing_dimensions) == 6
    assert response.ambiguity_score == 100
    assert len(response.client_questions) <= 5


def test_builder_preserves_original_request():
    original = "Build a 5-page website."

    response = build_brief_response(
        original_text=original,
        verified_items=[
            make_item(
                "5-page website",
                category="deliverable",
            )
        ],
    )

    assert response.original_text == original
    assert response.extracted_items[0].source_quote == "5-page website"


def test_builder_returns_all_six_brief_dimensions():
    response = build_brief_response(
        original_text="Build a website.",
        verified_items=[],
    )

    expected_dimensions = {
        "pages_or_scope",
        "core_features",
        "content_ownership",
        "deadline",
        "definition_of_done",
        "design_constraints",
    }

    assert set(response.draft_brief.keys()) == expected_dimensions


def test_ambiguity_score_stays_within_valid_range():
    response = build_brief_response(
        original_text="Build a website.",
        verified_items=[
            make_item(
                "modern website",
                category="deliverable",
            )
        ],
    )

    assert 0 <= response.ambiguity_score <= 100


def test_named_page_list_satisfies_scope_without_numeric_page_count():
    items = [
        make_item("E-commerce store", category="deliverable"),
        make_item("Home page", category="deliverable"),
        make_item("About page", category="deliverable"),
        make_item("Services page", category="deliverable"),
        make_item("Contact page", category="deliverable"),
        make_item("FAQ page", category="deliverable"),
    ]

    assert _dimension_is_satisfied("pages_or_scope", items)


def test_completion_testing_and_client_approval_are_definition_of_done():
    item = make_item(
        "The project is complete when all agreed features pass testing "
        "and the client approves the result.",
        category="deadline",
    )

    assert _classify_item_dimension(item) == "definition_of_done"
    assert _dimension_is_satisfied("definition_of_done", [item])


def test_brand_guidelines_are_not_content_ownership():
    item = make_item(
        "Follow the existing brand guidelines, including colours, "
        "typography, and logo usage.",
        category="responsibility",
    )

    assert _classify_item_dimension(item) == "design_constraints"
    assert not _dimension_is_satisfied("content_ownership", [item])


def test_client_image_provision_is_content_ownership():
    item = make_item(
        "The client will provide all required images and photographs.",
        category="responsibility",
    )

    assert _classify_item_dimension(item) == "content_ownership"
    # Images are assigned, but written copy still has no owner.
    assert not _dimension_is_satisfied("content_ownership", [item])


def test_copy_and_images_together_satisfy_content_ownership():
    item = make_item(
        "The client will provide the copy and images.",
        category="responsibility",
    )

    assert _dimension_is_satisfied("content_ownership", [item])


def test_unclear_deadlines_produce_one_question_and_one_penalty():
    first = make_item(
        "Delivered quickly",
        category="deadline",
        status="Unclear",
    )
    second = make_item(
        "Launch date is not yet decided",
        category="deadline",
        status="Unclear",
    )
    second.id = "test-2"

    response = build_brief_response(
        original_text="Deliver quickly.",
        verified_items=[first, second],
    )

    deadline_questions = [
        question for question in response.client_questions
        if question.target_dimension == "deadline"
    ]
    deadline_penalties = [
        entry for entry in response.score_ledger
        if entry.dimension == "deadline"
    ]

    assert len(deadline_questions) == 1
    assert len(deadline_penalties) == 1


def test_extra_confirmed_requirement_does_not_dilute_uncertainty():
    unclear = make_item(
        "modern website",
        category="deliverable",
        status="Unclear",
    )

    confirmed_one = make_item(
        "5-page website",
        category="deliverable",
    )
    confirmed_one.id = "test-2"

    confirmed_two = make_item(
        "6-page website",
        category="deliverable",
    )
    confirmed_two.id = "test-3"

    first = build_brief_response(
        original_text="Build a modern website.",
        verified_items=[unclear, confirmed_one],
    )

    second = build_brief_response(
        original_text="Build a modern website.",
        verified_items=[unclear, confirmed_one, confirmed_two],
    )

    assert second.ambiguity_score == first.ambiguity_score
