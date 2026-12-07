
import re

from app.schemas.brief import (
    BriefAnalysisResponse,
    ClientQuestion,
    ExtractedItem,
    MissingDimension,
)


# Subjective or open-ended terms requiring clarification.
VAGUE_TERMS_LEXICON: dict[str, str] = {
    "modern": "Subjective aesthetic term requires visual references or brand guidelines.",
    "clean": "Subjective design term needs layout examples or UI standards.",
    "simple": "Relative scope term needs an explicit list of included and excluded features.",
    "attractive": "Subjective visual term requires design direction or reference sites.",
    "user-friendly": "Subjective UX term needs target user flows or accessibility standards.",
    "intuitive": "Subjective UX term requires specific workflow expectations.",
    "asap": "Urgent phrasing lacks a concrete target date or milestone.",
    "quick": "Relative speed or timeline term needs a measurable target.",
    "quickly": "Relative timeline lacks a specific delivery date.",
    "fast": "Unquantified performance term needs a measurable performance target.",
    "soon": "Open-ended timeline lacks a fixed target date.",
    "seamless": "Unquantified integration term needs explicit technical behavior.",
    "scalable": "Unquantified architecture term needs concrete traffic or data targets.",
    "robust": "Subjective quality term needs specific reliability or error-handling criteria.",
    "etc": "Open-ended trailing phrase leaves additional items undefined.",
    "and more": "Open-ended trailing phrase leaves scope boundaries undefined.",
}


# Recognizable concrete dates.
_DATE_PATTERN = re.compile(
    r"\b(?:"
    r"20\d{2}-\d{2}-\d{2}"
    r"|\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+20\d{2}"
    r"|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,\s*|\s+)20\d{2}"
    r")\b",
    re.IGNORECASE,
)

_DURATION_PATTERN = re.compile(
    r"\b(?:within|in|over|for)\s+\d+\s*"
    r"(?:hours?|days?|weeks?|months?)\b",
    re.IGNORECASE,
)

_PERFORMANCE_PATTERN = re.compile(
    r"\b(?:within|under|below|less than|at most|no more than)\s*"
    r"\d+\s*(?:ms|milliseconds?|seconds?|secs?|minutes?)\b"
    r"|\b(?:load|respond|render|process|response)\b.{0,35}"
    r"\b\d+\s*(?:ms|milliseconds?|seconds?|secs?)\b",
    re.IGNORECASE,
)

_TRAFFIC_PATTERN = re.compile(
    r"\b\d+\s*(?:concurrent\s+)?(?:users?|requests?\s+per\s+second|"
    r"requests?/sec|records?|transactions?|gb|tb)\b",
    re.IGNORECASE,
)

_CONTENT_OWNERSHIP_PATTERN = re.compile(
    r"\b(?:"
    r"(?:client|customer|we|our team|your team)\s+"
    r"(?:will\s+)?(?:provide|supply|create|write|prepare|deliver)"
    r"|provided by (?:the client|client|customer|us|your team|our team)"
    r"|supplied by (?:the client|client|customer|us|your team|our team)"
    r"|we have (?:our )?(?:logo|content|copy|images?|photos?|assets?) ready"
    r")\b",
    re.IGNORECASE,
)


# The five required project brief dimensions.
DIMENSION_DEFAULTS: dict[str, tuple[str, str]] = {
    "pages_or_scope": (
        "Specific pages, screens, or deliverable boundaries are not clearly defined.",
        "Which exact pages, screens, or deliverables are included in scope for this release?",
    ),
    "core_features": (
        "Core functional workflows and feature behaviors are missing or underspecified.",
        "What are the must-have user flows and technical requirements for the core features?",
    ),
    "content_ownership": (
        "Who provides copy, images, branding assets, and data is not specified.",
        "Which content and assets (copy, images, branding, product data) will your team provide versus expect us to create?",
    ),
    "deadline": (
        "No concrete target launch date or milestone schedule is specified.",
        "What is your target launch date or key milestone deadline?",
    ),
    "definition_of_done": (
        "Acceptance criteria, deployment environment, and final sign-off conditions are unset.",
        "What specific acceptance criteria and deployment steps must be completed for final sign-off?",
    ),
}


def _has_relevant_override(term: str, quote: str) -> bool:
    """Check whether a measurable specification resolves a vague term."""

    if term in (
        "modern",
        "clean",
        "attractive",
        "user-friendly",
        "intuitive",
    ):
        return bool(
            re.search(
                r"\b(?:brand guidelines|design system|approved wireframe|"
                r"reference design|reference website|accessibility standard)\b",
                quote,
                re.IGNORECASE,
            )
        )

    if term == "simple":
        # Accept both "3-page website" and "3 pages".
        explicit_limit = re.search(
            r"\b(?:limited to|includes only|consists of|only|up to|exactly)"
            r"\s+\d+\s*[-–]?\s*(?:features?|screens?|pages?|modules?)\b",
            quote,
            re.IGNORECASE,
        )

        measurable_scope = re.search(
            r"\b\d+\s*[-–]?\s*(?:features?|screens?|pages?|modules?|sections?)\b",
            quote,
            re.IGNORECASE,
        )

        return bool(explicit_limit or measurable_scope)

    if term in ("asap", "quick", "quickly", "soon"):
        return bool(
            _DATE_PATTERN.search(quote)
            or _DURATION_PATTERN.search(quote)
        )

    if term == "fast":
        return bool(_PERFORMANCE_PATTERN.search(quote))

    if term == "seamless":
        has_integration_action = bool(
            re.search(
                r"\b(?:sync|synchroni[sz]e|transfer|retry|update|integrate)\b",
                quote,
                re.IGNORECASE,
            )
        )

        has_behavior = bool(
            re.search(
                r"\b(?:automatically|every \d+ minutes?|"
                r"without data loss|with retry)\b",
                quote,
                re.IGNORECASE,
            )
        )

        return has_integration_action and has_behavior

    if term == "scalable":
        return bool(_TRAFFIC_PATTERN.search(quote))

    if term == "robust":
        return bool(
            re.search(
                r"\b(?:99(?:\.\d+)?% uptime|error handling|"
                r"automatic recovery|retry mechanism)\b",
                quote,
                re.IGNORECASE,
            )
        )

    # "etc." and "and more" never receive automatic overrides.
    return False


def enforce_vague_term_rules(
    items: list[ExtractedItem],
) -> list[ExtractedItem]:
    """Downgrade Confirmed items containing unresolved vague terms."""

    updated: list[ExtractedItem] = []

    for item in items:
        copy_item = item.model_copy(deep=True)
        quote = copy_item.source_quote

        matched_reasons: list[str] = []

        for term, reason in VAGUE_TERMS_LEXICON.items():
            pattern = rf"\b{re.escape(term)}\b"

            if not re.search(pattern, quote, re.IGNORECASE):
                continue

            if not _has_relevant_override(term, quote):
                matched_reasons.append(f"{term}: {reason}")

        if copy_item.status == "Confirmed" and matched_reasons:
            copy_item.status = "Unclear"

            existing_note = copy_item.clarification_note
            new_notes = " ".join(matched_reasons)

            copy_item.clarification_note = (
                f"{existing_note} | {new_notes}"
                if existing_note
                else new_notes
            )

        updated.append(copy_item)

    return updated


def _classify_item_dimension(item: ExtractedItem) -> str:
    """Map an extracted requirement to one of the five project dimensions."""

    combined = f"{item.summary} {item.source_quote}".lower()

    # 1. Deadline.
    # Relative words such as "quick" are not automatically deadlines.
    if item.category == "deadline" or re.search(
        r"\b(?:deadline|due date|delivery date|launch date|"
        r"target date|go live by|deliver by|launch by|"
        r"timeline|milestone date)\b",
        combined,
    ):
        return "deadline"

    # 2. Content ownership.
    if item.category == "responsibility" or re.search(
        r"\b(?:logo|copy|content|photos?|images?|assets?|"
        r"branding|product data|provide|supplied by|"
        r"responsible for|we have .* ready)\b",
        combined,
    ):
        return "content_ownership"

    # 3. Definition of done.
    if re.search(
        r"\b(?:acceptance criteria|sign[-.]off|approval|"
        r"approved by|testing|qa|deployment|hosting|"
        r"handoff|completion criteria|done when|"
        r"all tests pass)\b",
        combined,
    ):
        return "definition_of_done"

    # 4. Pages and project scope.
    if item.category == "deliverable" or re.search(
        r"\b(?:pages?|screens?|website|mobile app|"
        r"e[-.]commerce store|platform|ios|android|"
        r"admin dashboard|deliverables?|project scope)\b",
        combined,
    ):
        return "pages_or_scope"

    # 5. Remaining functional requirements.
    return "core_features"


def _has_bounded_scope(item: ExtractedItem) -> bool:
    """Check scope boundaries using the original client quotation."""

    quote = item.source_quote

    has_count = bool(
        re.search(
            r"\b\d+\s*[-–]?\s*(?:pages?|screens?|modules?|sections?)\b",
            quote,
            re.IGNORECASE,
        )
    )

    has_boundary = bool(
        re.search(
            r"\b(?:limited to|includes only|consists of|"
            r"exactly|only the following)\b",
            quote,
            re.IGNORECASE,
        )
    )

    return has_count or has_boundary


def _dimension_is_satisfied(
    dimension: str,
    items: list[ExtractedItem],
) -> bool:
    """Require explicit, verified evidence before satisfying a dimension."""

    for item in items:
        if item.status != "Confirmed":
            continue

        if _classify_item_dimension(item) != dimension:
            continue

        text = f"{item.summary} {item.source_quote}".lower()
        quote = item.source_quote

        if dimension == "pages_or_scope":
            if _has_bounded_scope(item):
                return True

        elif dimension == "core_features":
            if item.category == "feature":
                return True

        elif dimension == "content_ownership":
            if _CONTENT_OWNERSHIP_PATTERN.search(quote):
                return True

        elif dimension == "deadline":
            if (
                item.category == "deadline"
                and (
                    _DATE_PATTERN.search(text)
                    or _DURATION_PATTERN.search(text)
                )
            ):
                return True

        elif dimension == "definition_of_done":
            if re.search(
                r"\b(?:acceptance criteria|sign[-.]off|"
                r"approved by|all tests pass|"
                r"completion criteria|done when)\b",
                text,
            ):
                return True

    return False


def build_brief_response(
    original_text: str,
    verified_items: list[ExtractedItem],
    used_fallback: bool = False,
) -> BriefAnalysisResponse:
    """Assemble the complete BriefAnalysisResponse from verified items."""

    items = enforce_vague_term_rules(verified_items)

    confirmed_by_dim: dict[str, list[str]] = {
        dimension: [] for dimension in DIMENSION_DEFAULTS
    }

    unclear_by_dim: dict[str, list[ExtractedItem]] = {
        dimension: [] for dimension in DIMENSION_DEFAULTS
    }

    for item in items:
        dimension = _classify_item_dimension(item)

        if item.status == "Confirmed":
            confirmed_by_dim[dimension].append(item.summary)
        else:
            unclear_by_dim[dimension].append(item)

    missing_dimensions: list[MissingDimension] = []
    draft_brief: dict[str, str] = {}

    for dimension, (missing_reason, _) in DIMENSION_DEFAULTS.items():
        confirmed = list(
            dict.fromkeys(confirmed_by_dim[dimension])
        )

        unclear = unclear_by_dim[dimension]

        satisfied = _dimension_is_satisfied(dimension, items)

        if satisfied:
            base = "; ".join(confirmed)

            if unclear:
                draft_brief[dimension] = (
                    f"{base} (additional clarifications pending)"
                )
            else:
                draft_brief[dimension] = base

        else:
            missing_dimensions.append(
                MissingDimension(
                    dimension=dimension,
                    reason=missing_reason,
                )
            )

            mentioned = confirmed + [
                item.summary for item in unclear
            ]

            if mentioned:
                draft_brief[dimension] = (
                    "To be confirmed. Mentioned: "
                    + "; ".join(mentioned[:3])
                )
            else:
                draft_brief[dimension] = "To be confirmed"

    # Build the deliverables checklist.
    deliverables_checklist = list(
        dict.fromkeys(
            item.summary
            for item in items
            if item.status == "Confirmed"
            and item.category in ("deliverable", "feature")
        )
    )

    if not deliverables_checklist:
        deliverables_checklist.append(
            "Confirm core deliverables and project scope with client"
        )

    if missing_dimensions or any(
        item.status == "Unclear" for item in items
    ):
        deliverables_checklist.append(
            "Resolve open clarification questions before finalizing scope"
        )

    # Build prioritized clarification questions.
    questions: list[ClientQuestion] = []
    asked_dimensions: set[str] = set()
    seen_topics: set[str] = set()

    # Prioritize unclear extracted requirements.
    for item in items:
        if item.status != "Unclear" or len(questions) >= 5:
            continue

        dimension = _classify_item_dimension(item)
        topic_key = f"{dimension}:{item.source_quote.lower()}"

        if topic_key in seen_topics:
            continue

        seen_topics.add(topic_key)

        if dimension in asked_dimensions:
            continue

        asked_dimensions.add(dimension)

        questions.append(
            ClientQuestion(
                priority=len(questions) + 1,
                related_to=dimension,
                question=(
                    f"Regarding '{item.source_quote}' "
                    f"({item.summary}): can you specify the exact "
                    "requirements or measurable target?"
                ),
            )
        )

    # Fill remaining slots with missing dimensions.
    for missing in missing_dimensions:
        if len(questions) >= 5:
            break

        if missing.dimension in asked_dimensions:
            continue

        asked_dimensions.add(missing.dimension)

        _, default_question = DIMENSION_DEFAULTS[missing.dimension]

        questions.append(
            ClientQuestion(
                priority=len(questions) + 1,
                related_to=missing.dimension,
                question=default_question,
            )
        )

    # Calculate deterministic ambiguity score.
    total_items = len(items)

    unclear_count = sum(
        1 for item in items if item.status == "Unclear"
    )

    unclear_ratio = (
        unclear_count / total_items
        if total_items > 0
        else 1.0
    )

    missing_ratio = (
        len(missing_dimensions) / len(DIMENSION_DEFAULTS)
    )

    raw_score = round(
        (unclear_ratio * 50) + (missing_ratio * 50)
    )

    ambiguity_score = max(0, min(100, raw_score))

    return BriefAnalysisResponse(
        original_text=original_text,
        extracted_items=items,
        missing_dimensions=missing_dimensions,
        draft_brief=draft_brief,
        deliverables_checklist=deliverables_checklist,
        client_questions=questions,
        ambiguity_score=ambiguity_score,
        used_fallback=used_fallback,
    )
