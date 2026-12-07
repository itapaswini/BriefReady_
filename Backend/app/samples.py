
from app.schemas.brief import (
    BriefAnalysisResponse,
    ClientQuestion,
    ExtractedItem,
    MissingDimension,
)


SAMPLES: dict[str, BriefAnalysisResponse] = {

    # --------------------------------------------------
    # SAMPLE 1: DENTAL CLINIC WEBSITE
    # --------------------------------------------------

    "dental_clinic": BriefAnalysisResponse(
        original_text=(
            "Hi, we need a modern 5-page website for our dental clinic launched ASAP. "
            "Patients should be able to book appointments online. We have our logo ready."
        ),

        extracted_items=[
            ExtractedItem(
                id="sample-1",
                category="deliverable",
                status="Confirmed",
                summary="5-page website for a dental clinic",
                source_quote="5-page website for our dental clinic",
                start=21,
                end=57,
            ),
            ExtractedItem(
                id="sample-2",
                category="feature",
                status="Confirmed",
                summary="Online appointment booking",
                source_quote="book appointments online",
                start=100,
                end=124,
            ),
            ExtractedItem(
                id="sample-3",
                category="constraint",
                status="Confirmed",
                summary="Client already has a brand logo",
                source_quote="We have our logo ready",
                start=126,
                end=148,
            ),
            ExtractedItem(
                id="sample-4",
                category="constraint",
                status="Unclear",
                summary="Subjective aesthetic expectation ('modern')",
                source_quote="modern",
                start=14,
                end=20,
                clarification_note="No design references or visual examples provided.",
            ),
            ExtractedItem(
                id="sample-5",
                category="deadline",
                status="Unclear",
                summary="Urgent timeline ('ASAP') without a fixed date",
                source_quote="ASAP",
                start=67,
                end=71,
                clarification_note="No target launch date or event milestone specified.",
            ),
        ],

        missing_dimensions=[
            MissingDimension(
                dimension="pages_or_scope",
                reason="Which specific 5 pages are needed is not listed.",
            ),
            MissingDimension(
                dimension="content_ownership",
                reason="Who supplies clinic copy and photos is not specified.",
            ),
            MissingDimension(
                dimension="definition_of_done",
                reason="Acceptance criteria, hosting setup, and sign-off rules are unset.",
            ),
        ],

        draft_brief={
            "pages_or_scope": "5-page website for a dental clinic (specific pages to be confirmed)",
            "core_features": "Online appointment booking (workflow details to be confirmed)",
            "content_ownership": "Logo ready from client; remaining copy/media to be confirmed",
            "deadline": "To be confirmed ('ASAP' stated without a date)",
            "definition_of_done": "To be confirmed",
        },

        deliverables_checklist=[
            "5-page dental clinic website",
            "Online appointment booking flow",
            "Client logo integration",
            "Confirm specific page list, content ownership, and launch date",
        ],

        client_questions=[
            ClientQuestion(
                priority=1,
                related_to="deadline",
                question="Do you have a specific target launch date or milestone behind 'ASAP'?",
            ),
            ClientQuestion(
                priority=2,
                related_to="core_features",
                question="Should online booking sync with a scheduling tool or send requests by email?",
            ),
            ClientQuestion(
                priority=3,
                related_to="pages_or_scope",
                question="Which 5 pages do you want included, and who will provide copy and photos?",
            ),
        ],

        ambiguity_score=55,
        used_fallback=True,
    ),

    # --------------------------------------------------
    # SAMPLE 2: E-COMMERCE WEBSITE
    # --------------------------------------------------

    "ecommerce": BriefAnalysisResponse(
        original_text=(
            "We want an e-commerce store with payments, customer accounts, "
            "and an attractive interface delivered quickly."
        ),

        extracted_items=[
            ExtractedItem(
                id="sample-ec-1",
                category="deliverable",
                status="Confirmed",
                summary="E-commerce store",
                source_quote="e-commerce store",
                start=11,
                end=27,
            ),
            ExtractedItem(
                id="sample-ec-2",
                category="feature",
                status="Confirmed",
                summary="Payment functionality",
                source_quote="payments",
                start=33,
                end=41,
            ),
            ExtractedItem(
                id="sample-ec-3",
                category="feature",
                status="Confirmed",
                summary="Customer accounts",
                source_quote="customer accounts",
                start=43,
                end=60,
            ),
            ExtractedItem(
                id="sample-ec-4",
                category="constraint",
                status="Unclear",
                summary="Subjective design goal ('attractive')",
                source_quote="attractive",
                start=69,
                end=79,
                clarification_note="No visual direction or reference stores provided.",
            ),
            ExtractedItem(
                id="sample-ec-5",
                category="deadline",
                status="Unclear",
                summary="Vague timeline ('quickly')",
                source_quote="quickly",
                start=100,
                end=107,
                clarification_note="No target launch date specified.",
            ),
        ],

        missing_dimensions=[
            MissingDimension(
                dimension="pages_or_scope",
                reason="Product catalog size, categories, and key pages are not specified.",
            ),
            MissingDimension(
                dimension="content_ownership",
                reason="Product descriptions, pricing, and images ownership is not stated.",
            ),
            MissingDimension(
                dimension="definition_of_done",
                reason="Payment gateway, shipping/tax rules, and launch criteria are unset.",
            ),
        ],

        draft_brief={
            "pages_or_scope": "E-commerce store (catalog size and page scope to be confirmed)",
            "core_features": "Payments and customer accounts (details to be confirmed)",
            "content_ownership": "To be confirmed",
            "deadline": "To be confirmed ('quickly' stated without a date)",
            "definition_of_done": "To be confirmed",
        },

        deliverables_checklist=[
            "E-commerce storefront",
            "Payment integration",
            "Customer account flow",
            "Confirm catalog scope, payment provider, and target date",
        ],

        client_questions=[
            ClientQuestion(
                priority=1,
                related_to="deadline",
                question="What target launch date are you aiming for instead of 'quickly'?",
            ),
            ClientQuestion(
                priority=2,
                related_to="core_features",
                question="Which payment gateways and currencies do you need to support?",
            ),
            ClientQuestion(
                priority=3,
                related_to="pages_or_scope",
                question="Roughly how many products/categories will launch, and who supplies product content?",
            ),
        ],

        ambiguity_score=60,
        used_fallback=True,
    ),

    # --------------------------------------------------
    # SAMPLE 3: FITNESS MOBILE APP
    # --------------------------------------------------

    "fitness_app": BriefAnalysisResponse(
        original_text=(
            "Looking to build a simple mobile fitness app with progress tracking "
            "and push/email notifications."
        ),

        extracted_items=[
            ExtractedItem(
                id="sample-fa-1",
                category="deliverable",
                status="Confirmed",
                summary="Mobile fitness app",
                source_quote="mobile fitness app",
                start=26,
                end=44,
            ),
            ExtractedItem(
                id="sample-fa-2",
                category="feature",
                status="Confirmed",
                summary="Progress tracking",
                source_quote="progress tracking",
                start=50,
                end=67,
            ),
            ExtractedItem(
                id="sample-fa-3",
                category="feature",
                status="Confirmed",
                summary="Notifications",
                source_quote="notifications",
                start=83,
                end=96,
            ),
            ExtractedItem(
                id="sample-fa-4",
                category="constraint",
                status="Unclear",
                summary="Subjective scope term ('simple')",
                source_quote="simple",
                start=19,
                end=25,
                clarification_note="No clear definition of MVP vs. extra features.",
            ),
        ],

        missing_dimensions=[
            MissingDimension(
                dimension="pages_or_scope",
                reason="Target platforms (iOS, Android, or both) and screens are not specified.",
            ),
            MissingDimension(
                dimension="content_ownership",
                reason="Workout routines, exercises, or media ownership is not stated.",
            ),
            MissingDimension(
                dimension="deadline",
                reason="No target launch or milestone date provided.",
            ),
            MissingDimension(
                dimension="definition_of_done",
                reason="App store release and acceptance criteria are not defined.",
            ),
        ],

        draft_brief={
            "pages_or_scope": "Mobile fitness app (platforms and screens to be confirmed)",
            "core_features": "Progress tracking and notifications (metrics and triggers to be confirmed)",
            "content_ownership": "To be confirmed",
            "deadline": "To be confirmed",
            "definition_of_done": "To be confirmed",
        },

        deliverables_checklist=[
            "Mobile fitness app",
            "Progress tracking view",
            "Notifications setup",
            "Confirm target OS platforms, workout content, and launch timeline",
        ],

        client_questions=[
            ClientQuestion(
                priority=1,
                related_to="pages_or_scope",
                question="Should the app target iOS, Android, or both?",
            ),
            ClientQuestion(
                priority=2,
                related_to="core_features",
                question="What specific progress metrics and notification triggers are required for v1?",
            ),
            ClientQuestion(
                priority=3,
                related_to="deadline",
                question="Do you have a target launch date or timeline in mind?",
            ),
        ],

        ambiguity_score=65,
        used_fallback=True,
    ),
}
