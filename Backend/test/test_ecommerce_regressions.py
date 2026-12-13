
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


def test_quickly_never_satisfies_ecommerce_deadline() -> None:
    original_text = (
        "We want an e-commerce store delivered quickly."
    )

    item = make_item(
        "ec-deadline-1",
        "deadline",
        "Unclear",
        "Launch timeline is vague",
        "delivered quickly",
    )

    result = build_brief_response(original_text, [item])

    assert any(
        missing.dimension == "deadline"
        for missing in result.missing_dimensions
    )


def test_ecommerce_store_without_catalog_scope_is_incomplete() -> None:
    original_text = (
        "We want an e-commerce store with payments and customer accounts."
    )

    item = make_item(
        "ec-scope-1",
        "deliverable",
        "Confirmed",
        "E-commerce store",
        "e-commerce store",
    )

    result = build_brief_response(original_text, [item])

    assert any(
        missing.dimension == "pages_or_scope"
        for missing in result.missing_dimensions
    )


def test_payment_and_customer_accounts_are_functional_features() -> None:
    payment = make_item(
        "ec-feature-1",
        "feature",
        "Confirmed",
        "Payment functionality",
        "payments",
    )

    accounts = make_item(
        "ec-feature-2",
        "feature",
        "Confirmed",
        "Customer accounts",
        "customer accounts",
    )

    assert _classify_item_dimension(payment) == "core_features"
    assert _classify_item_dimension(accounts) == "core_features"


def test_attractive_design_is_not_a_functional_feature() -> None:
    item = make_item(
        "ec-design-1",
        "constraint",
        "Unclear",
        "Attractive interface",
        "attractive interface",
    )

    assert _classify_item_dimension(item) == "design_constraints"

    result = build_brief_response(
        "We want an attractive interface.",
        [item],
    )

    assert "design_constraints" in result.draft_brief


def test_missing_product_content_ownership_is_reported() -> None:
    original_text = (
        "We want an e-commerce store with payments."
    )

    items = [
        make_item(
            "ec-deliverable-1",
            "deliverable",
            "Confirmed",
            "E-commerce store",
            "e-commerce store",
        ),
        make_item(
            "ec-feature-1",
            "feature",
            "Confirmed",
            "Payment functionality",
            "payments",
        ),
    ]

    result = build_brief_response(original_text, items)

    assert any(
        missing.dimension == "content_ownership"
        for missing in result.missing_dimensions
    )


def test_vague_ecommerce_launch_answer_does_not_create_second_deadline() -> None:
    original = make_item(
        "ec-deadline-original",
        "deadline",
        "Unclear",
        "Launch date is unspecified",
        "delivered quickly",
    )

    answer = make_item(
        "ec-deadline-answer",
        "deadline",
        "Unclear",
        "Launch date remains unconfirmed",
        "We will decide the launch date later.",
    ).model_copy(
        update={
            "source_type": "clarification_answer",
            "source_question": "What is your target launch date?",
            "linked_requirement_id": "ec-deadline-original",
        }
    )

    result = build_brief_response(
        "We want an e-commerce store delivered quickly.",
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


def test_ecommerce_analysis_returns_auditable_score_ledger() -> None:
    original_text = (
        "We want an e-commerce store delivered quickly."
    )

    item = make_item(
        "ec-deadline-1",
        "deadline",
        "Unclear",
        "Launch timeline is vague",
        "delivered quickly",
    )

    result = build_brief_response(original_text, [item])

    assert result.score_ledger
    assert (
        result.initial_score
        + sum(entry.delta for entry in result.score_ledger)
        == result.ambiguity_score
    )
