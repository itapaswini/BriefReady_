
import re
from typing import Literal, cast

from app.schemas.brief import (
    BriefAnalysisResponse,
    ClientQuestion,
    CoreDimension,
    Dimension,
    DimensionEvaluation,
    ExtractedItem,
    MissingDimension,
)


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
    r"\b\d+\s*(?:concurrent\s+)?(?:users?|requests\s+per\s+second|"
    r"requests?/sec|records?|transactions?|gb|tb)\b",
    re.IGNORECASE,
)


_CONTENT_OWNERSHIP_PATTERN = re.compile(
    r"\b(?:"
    r"(?:client|customer|we|our team|your team)\s+"
    r"(?:will\s+)?"
    r"(?:provide|supply|create|write|prepare|deliver|source)"
    r"\s+"
    r"(?:(?![.!?]).){0,100}?"
    r"\b(?:"
    r"copy|content|text|images?|photos?|pictures?|"
    r"logos?|branding|brand assets?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data|"
    r"written content|website copy|app content"
    r")\b"
    r"|"
    r"\b(?:"
    r"copy|content|text|images?|photos?|pictures?|"
    r"logos?|branding|brand assets?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data|"
    r"written content|website copy|app content"
    r")\b"
    r".{0,60}?\b(?:provided|supplied|created|written|prepared|delivered|sourced)"
    r"\s+by\s+(?:the client|client|customer|us|your team|our team)\b"
    r"|"
    r"we have (?:our )?(?:logo|content|copy|text|images?|photos?|assets?) ready"
    r")\b",
    re.IGNORECASE,
)

# Logo readiness alone does not establish ownership of substantive content.
_CONTENT_DELIVERY_PATTERN = re.compile(
    r"\b(?:"
    r"(?:client|customer|we|our team|your team)\s+"
    r"(?:will\s+)?(?:provide|supply|create|write|prepare|deliver|source)"
    r"\s+(?:(?![.!?]).){0,100}?"
    r"\b(?:copy|content|text|images?|photos?|pictures?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data)\b"
    r"|"
    r"\b(?:copy|content|text|images?|photos?|pictures?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data)\b"
    r".{0,60}?\b(?:provided|supplied|created|written|prepared|delivered|sourced)"
    r"\s+by\s+(?:the client|client|customer|us|your team|our team)\b"
    r"|"
    r"\bwe have (?:our )?(?:content|copy|text|images?|photos?) ready\b"
    r")",
    re.IGNORECASE,
)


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


QUESTION_PRIORITY: dict[str, int] = {
    "pages_or_scope": 1,
    "core_features": 1,
    "deadline": 2,
    "content_ownership": 3,
    "definition_of_done": 4,
    "design_constraints": 5,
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

    return False


def enforce_vague_term_rules(
    items: list[ExtractedItem],
) -> list[ExtractedItem]:
    """Downgrade Confirmed items containing unresolved vague terms."""

    updated: list[ExtractedItem] = []

    for item in items:
        copy_item = item.model_copy(deep=True)

        if copy_item.resolved_by:
            updated.append(copy_item)
            continue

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


def _classify_item_dimension(item: ExtractedItem) -> Dimension:
    """Map evidence to the most specific brief dimension."""

    combined = f"{item.summary} {item.source_quote}".lower()
    note = (item.clarification_note or "").lower()

    if "project-type conflict:" in note:
        return "pages_or_scope"

    if re.search(
        r"\b(?:acceptance criteria|sign[-.]off|approved by|"
        r"client approval|client approves|testing|qa|deployment|hosting|"
        r"handoff|completion criteria|done when|complete when|"
        r"project is complete|feature testing|all tests pass)\b",
        combined,
    ):
        return "definition_of_done"

    if re.search(
        r"\b(?:brand guidelines|typography|logo usage|colour palette|color palette)\b",
        combined,
    ):
        return "core_features"

    if re.search(
        r"\b(?:modern|clean|attractive|user-friendly|intuitive|"
        r"aesthetic|visual direction|design style|reference design)\b",
        combined,
    ):
        return "design_constraints"

    if re.search(
        r"\b(?:design|visual|ui|ux|layout|colour|color|interface|"
        r"wireframe)\b",
        combined,
    ):
        return "design_constraints"

    if (
        _CONTENT_OWNERSHIP_PATTERN.search(item.source_quote)
        or (
            item.category == "responsibility"
            and re.search(
                r"\b(?:copy|content|text|images?|photos?|pictures?|"
                r"logos?|brand assets?|product data|catalogue data|"
                r"catalog data)\b",
                combined,
            )
        )
    ):
        return "content_ownership"

    if item.category == "deadline" or re.search(
        r"\b(?:deadline|due date|delivery date|launch date|"
        r"target date|go live by|deliver by|launch by|"
        r"timeline|milestone date)\b",
        combined,
    ):
        return "deadline"

    if item.category == "deliverable" or re.search(
        r"\b(?:pages?|screens?|website|mobile app|"
        r"e[-.]commerce store|platform|ios|android|"
        r"admin dashboard|deliverables?|project scope)\b",
        combined,
    ):
        return "pages_or_scope"

    return "core_features"


def _has_bounded_scope(item: ExtractedItem) -> bool:
    """
    A page count alone is insufficient.
    A bounded website scope must also identify its actual pages.
    """

    quote = item.source_quote

    has_count = bool(
        re.search(
            r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
            r"\s*[-–]?\s*(?:pages?|screens?|modules?|sections?)\b",
            quote,
            re.IGNORECASE,
        )
    )

    has_project_deliverable = bool(
        re.search(
            r"\b(?:website|web\s+site|store|platform|mobile\s+app|"
            r"application)\b",
            quote,
            re.IGNORECASE,
        )
    )

    return (
        has_count
        and has_project_deliverable
        and _has_multiple_named_pages([item])
    )


_PAGE_NAME_PATTERN = re.compile(
    r"\b(home|about|services?|contact|faq|pricing|"
    r"product\s+detail|products?|cart|checkout|blog|"
    r"portfolio|team|careers?|testimonials?)\b",
    re.IGNORECASE,
)

_STANDALONE_PAGE_PATTERN = re.compile(
    r"^\s*(?:the\s+)?"
    r"(home|about|services?|contact|faq|pricing|"
    r"product\s+detail|products?|cart|checkout|blog|"
    r"portfolio|team|careers?|testimonials?)"
    r"\s*(?:page|screen)?\s*[.!]?\s*$",
    re.IGNORECASE,
)


def _has_multiple_named_pages(items: list[ExtractedItem]) -> bool:
    """
    Recognize multiple distinct named pages across separate requirements
    or explicit page lists.

    Supports standalone items such as Home page and About page,
    as well as explicit lists such as 'Pages include Home and Contact'.

    A numeric page count alone never qualifies.
    """

    page_names: set[str] = set()

    list_context_pattern = re.compile(
        r"\b(?:pages?|screens?)\s*(?:include|are|:|will be)\b"
        r"|\b(?:include|including|consisting of)\b",
        re.IGNORECASE,
    )

    for item in items:
        if item.status != "Confirmed":
            continue

        if item.category != "deliverable":
            continue

        # Examine the two fields separately to avoid duplicated text.
        texts = [item.summary.strip(), item.source_quote.strip()]

        for text in texts:
            if not text:
                continue

            standalone_match = _STANDALONE_PAGE_PATTERN.fullmatch(text)

            if standalone_match:
                name = re.sub(
                    r"\s+",
                    " ",
                    standalone_match.group(1).casefold(),
                ).strip()

                page_names.add(name)
                continue

            if not list_context_pattern.search(text):
                continue

            for name in _PAGE_NAME_PATTERN.findall(text):
                normalized = re.sub(
                    r"\s+",
                    " ",
                    name.casefold(),
                ).strip()

                page_names.add(normalized)

    return len(page_names) >= 2


def _has_explicit_content_ownership(item: ExtractedItem) -> bool:
    """Require an owner for substantive content, not just a ready logo."""

    return bool(
        _CONTENT_DELIVERY_PATTERN.search(item.source_quote)
    )


def _dimension_is_satisfied(
    dimension: str,
    items: list[ExtractedItem],
) -> bool:
    """Require explicit, verified evidence before satisfying a dimension."""

    eligible = [
        item for item in items
        if not item.resolved_by
        and not item.linked_requirement_id
        and item.status == "Confirmed"
        and _classify_item_dimension(item) == dimension
    ]

    if dimension == "pages_or_scope":
        return (
            _has_multiple_named_pages(eligible)
            or any(_has_bounded_scope(item) for item in eligible)
        )

    for item in eligible:
        text = f"{item.summary} {item.source_quote}".lower()

        if dimension == "core_features":
            if item.category == "feature":
                return True

        elif dimension == "content_ownership":
            if _has_explicit_content_ownership(item):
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
                r"approved by|client approval|client approves|"
                r"all tests pass|all agreed features pass testing|"
                r"feature testing|completion criteria|done when|"
                r"complete when|project is complete)\b",
                text,
            ):
                return True

    return False


def _extract_page_list(items: list[ExtractedItem]) -> str | None:
    """Extract a specific page list from a verified client quotation."""

    pattern = re.compile(
        r"\bpages?\s+(?:will be|are|include|includes|:)\s*(.+?)(?:[.!?]|$)",
        re.IGNORECASE,
    )

    for item in items:
        match = pattern.search(item.source_quote)

        if match:
            return match.group(1).strip().rstrip(" .")

    return None


def _unique_summaries(items: list[ExtractedItem]) -> list[str]:
    """Remove exact duplicate summaries while preserving order."""

    summaries: list[str] = []
    seen: set[str] = set()

    for item in items:
        summary = item.summary.strip()
        key = re.sub(r"\s+", " ", summary).casefold()

        if key and key not in seen:
            seen.add(key)
            summaries.append(summary)

    return summaries


def _build_scope_summary(items: list[ExtractedItem]) -> str:
    """Combine broad scope with a more specific page list."""

    summaries = _unique_summaries(items)
    page_list = _extract_page_list(items)

    if page_list:
        base = next(
            (
                summary for summary in summaries
                if re.search(
                    r"\b(?:website|store|platform|app)\b",
                    summary,
                    re.I,
                )
                and not re.search(
                    r"\b(?:specific pages|following pages)\b",
                    summary,
                    re.I,
                )
            ),
            summaries[0] if summaries else "Project scope",
        )
        return f"{base}; pages: {page_list}"

    return "; ".join(summaries)


def _clarification_action(item: ExtractedItem) -> str:
    """Turn an unresolved requirement into a checklist action."""

    dimension = _classify_item_dimension(item)

    actions = {
        "design_constraints": "Clarify the visual design constraints for:",
        "core_features": "Clarify the functional feature requirements for:",
        "pages_or_scope": "Confirm the included pages and scope boundaries for:",
        "content_ownership": "Confirm content and asset ownership for:",
        "deadline": "Confirm a fixed date or milestone for:",
        "definition_of_done": "Define acceptance and completion criteria for:",
    }

    return f"{actions[dimension]} {item.summary}"


def _has_blocking_conflict(
    dimension: str,
    items: list[ExtractedItem],
) -> bool:
    """Prevent contradictory evidence from satisfying a dimension."""

    for item in items:
        if item.status != "Unclear":
            continue

        if _classify_item_dimension(item) != dimension:
            continue

        note = (item.clarification_note or "").lower()

        if (
            "conflicting ownership:" in note
            or "project-type conflict:" in note
        ):
            return True

    return False


def _atomic_topic(item: ExtractedItem) -> str:
    """Create a concise label for the single decision in an item."""

    summary = re.sub(r"\s+", " ", item.summary).strip()
    summary = re.sub(r"^[\W_]+|[\W_]+$", "", summary)

    if summary:
        return summary[:120]

    quote = re.sub(r"\s+", " ", item.source_quote).strip()
    return quote[:120] or "Unspecified requirement"


def _question_for_item(
    item: ExtractedItem,
    dimension: Dimension,
) -> str:
    """Generate one focused question for one unresolved requirement."""

    topic = _atomic_topic(item)

    if dimension == "pages_or_scope":
        return (
            f"For {topic}, which exact pages, screens, or deliverables "
            "must be included?"
        )

    if dimension == "core_features":
        return (
            f"For {topic}, what exact behaviour should this feature "
            "support?"
        )

    if dimension == "content_ownership":
        return (
            f"For {topic}, who will provide this content or asset: "
            "your team or the development team?"
        )

    if dimension == "deadline":
        return (
            f"For {topic}, what specific date or timeframe should "
            "the project meet?"
        )

    if dimension == "definition_of_done":
        return (
            f"For {topic}, what measurable condition must be met "
            "for this work to be accepted?"
        )

    if dimension == "design_constraints":
        return (
            f"For {topic}, what specific visual direction or design "
            "standard should be followed?"
        )

    return f"What exact requirement should be confirmed for {topic}?"


def _normalise_topic(value: str) -> str:
    """Normalize a topic for duplicate-question detection."""

    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _make_client_question(
    *,
    priority: int,
    dimension: Dimension,
    topic: str,
    question: str,
) -> ClientQuestion:
    """Build a schema-compatible, classified clarification question."""

    return ClientQuestion(
        priority=priority,
        related_to=dimension,
        target_dimension=dimension,
        atomic_topic=topic,
        question=question,
    )


def _generate_clarification_questions(
    active_items: list[ExtractedItem],
    missing_dimensions: list[MissingDimension],
    limit: int = 5,
) -> list[ClientQuestion]:
    """Generate distinct, atomic questions without limiting one per dimension."""

    candidates: list[
        tuple[int, int, Dimension, str, str]
    ] = []

    seen_topics: set[str] = set()

    for index, item in enumerate(active_items):
        if item.status != "Unclear":
            continue

        dimension = _classify_item_dimension(item)
        topic = _atomic_topic(item)
        topic_key = f"{dimension}:{_normalise_topic(topic)}"

        if topic_key in seen_topics:
            continue

        seen_topics.add(topic_key)
        question = _question_for_item(item, dimension)

        candidates.append(
            (
                QUESTION_PRIORITY[dimension],
                index,
                dimension,
                topic,
                question,
            )
        )

    candidates.sort(key=lambda candidate: (candidate[0], candidate[1]))

    questions: list[ClientQuestion] = []
    represented_dimensions: set[str] = set()

    for _, _, dimension, topic, question in candidates:
        if len(questions) >= limit:
            break

        questions.append(
            _make_client_question(
                priority=len(questions) + 1,
                dimension=dimension,
                topic=topic,
                question=question,
            )
        )

        represented_dimensions.add(dimension)

    for missing in missing_dimensions:
        if len(questions) >= limit:
            break

        dimension = cast(Dimension, missing.dimension)

        if dimension in represented_dimensions:
            continue

        _, default_question = DIMENSION_DEFAULTS[dimension]

        topic = {
            "pages_or_scope": "Project scope boundaries",
            "core_features": "Core feature workflows",
            "content_ownership": "Content and asset ownership",
            "deadline": "Project delivery date",
            "definition_of_done": "Acceptance and sign-off criteria",
        }[dimension]

        questions.append(
            _make_client_question(
                priority=len(questions) + 1,
                dimension=dimension,
                topic=topic,
                question=default_question,
            )
        )

        represented_dimensions.add(dimension)

    return questions


def build_brief_response(
    original_text: str,
    verified_items: list[ExtractedItem],
    used_fallback: bool = False,
) -> BriefAnalysisResponse:
    """Assemble the complete BriefAnalysisResponse from verified items."""

    items = enforce_vague_term_rules(verified_items)

    active_items = [
        item for item in items
        if not item.resolved_by and not item.linked_requirement_id
    ]

    confirmed_by_dim: dict[str, list[ExtractedItem]] = {
        dimension: [] for dimension in DIMENSION_DEFAULTS
    }

    unclear_by_dim: dict[str, list[ExtractedItem]] = {
        dimension: [] for dimension in DIMENSION_DEFAULTS
    }

    design_items = [
        item for item in active_items
        if _classify_item_dimension(item) == "design_constraints"
    ]

    for item in active_items:
        dimension = _classify_item_dimension(item)

        if dimension == "design_constraints":
            continue

        if item.status == "Confirmed":
            confirmed_by_dim[dimension].append(item)
        else:
            unclear_by_dim[dimension].append(item)

    missing_dimensions: list[MissingDimension] = []
    dimension_evaluations: list[DimensionEvaluation] = []
    draft_brief: dict[str, str] = {}

    for dimension, (missing_reason, _) in DIMENSION_DEFAULTS.items():
        confirmed_items = confirmed_by_dim[dimension]
        unclear_items = unclear_by_dim[dimension]

        if dimension == "pages_or_scope":
            confirmed_text = _build_scope_summary(confirmed_items)
        else:
            confirmed_text = "; ".join(_unique_summaries(confirmed_items))

        satisfied = (
            _dimension_is_satisfied(dimension, active_items)
            and not _has_blocking_conflict(dimension, active_items)
        )

        mentioned_items = confirmed_items + unclear_items
        mentioned = bool(mentioned_items)

        evidence = list(dict.fromkeys(
            item.source_quote.strip()
            for item in mentioned_items
            if item.source_quote.strip()
        ))

        if satisfied:
            evaluation_reason = (
                "Explicit, confirmed evidence sufficiently specifies this dimension."
            )
            draft_brief[dimension] = confirmed_text

        elif mentioned:
            evaluation_reason = (
                "This dimension is mentioned, but the available evidence "
                "does not establish that it is sufficiently specified. "
                + missing_reason
            )

            missing_dimensions.append(
                MissingDimension(
                    dimension=cast(CoreDimension, dimension),
                    reason=missing_reason,
                )
            )

            mentioned_summaries = _unique_summaries(mentioned_items)

            draft_brief[dimension] = (
                "To be confirmed. Mentioned: "
                + "; ".join(mentioned_summaries[:3])
            )

        else:
            evaluation_reason = missing_reason

            missing_dimensions.append(
                MissingDimension(
                    dimension=cast(CoreDimension, dimension),
                    reason=missing_reason,
                )
            )

            draft_brief[dimension] = "To be confirmed"

        dimension_evaluations.append(
            DimensionEvaluation(
                dimension=cast(CoreDimension, dimension),
                mentioned=mentioned,
                sufficiently_specified=satisfied,
                reason=evaluation_reason,
                evidence=evidence,
            )
        )

    if design_items:
        design_confirmed = [
            item for item in design_items
            if item.status == "Confirmed"
        ]

        design_unclear = [
            item for item in design_items
            if item.status == "Unclear"
        ]

        design_summaries = _unique_summaries(
            design_confirmed + design_unclear
        )

        draft_brief["design_constraints"] = (
            "; ".join(_unique_summaries(design_confirmed))
            if design_confirmed
            else (
                "To be confirmed. Mentioned: "
                + "; ".join(design_summaries[:3])
            )
        )

    questions = _generate_clarification_questions(
        active_items=active_items,
        missing_dimensions=missing_dimensions,
        limit=5,
    )

    deliverables_checklist: list[str] = []

    scope_items = [
        item for item in confirmed_by_dim["pages_or_scope"]
        if item.category == "deliverable"
    ]

    if scope_items:
        deliverables_checklist.append(
            _build_scope_summary(scope_items)
        )

    for item in active_items:
        if (
            item.status == "Confirmed"
            and item.category == "feature"
            and _classify_item_dimension(item) == "core_features"
        ):
            summary = item.summary.strip()

            if summary and summary not in deliverables_checklist:
                deliverables_checklist.append(summary)

    if not deliverables_checklist:
        deliverables_checklist.append(
            "Confirm core deliverables and project scope with client"
        )

    for item in active_items:
        if item.status == "Unclear":
            action = _clarification_action(item)

            if action not in deliverables_checklist:
                deliverables_checklist.append(action)

    missing_actions = {
        "definition_of_done": (
            "Define acceptance criteria, deployment environment, "
            "and final sign-off conditions"
        ),
        "pages_or_scope": (
            "Confirm the exact pages, screens, and scope boundaries"
        ),
        "core_features": "Specify the required core feature workflows",
        "content_ownership": (
            "Confirm who supplies copy, images, and other assets"
        ),
        "deadline": "Confirm the target launch date and key milestones",
    }

    for missing in missing_dimensions:
        action = missing_actions[missing.dimension]

        if action not in deliverables_checklist:
            deliverables_checklist.append(action)

    score_ledger = []

    unclear_dimensions = {
        _classify_item_dimension(item)
        for item in active_items
        if item.status == "Unclear"
        and _classify_item_dimension(item) in DIMENSION_DEFAULTS
    }

    for dimension in sorted(unclear_dimensions):
        score_ledger.append(
            {
                "rule": "UNRESOLVED_DIMENSION",
                "delta": 10,
                "dimension": dimension,
                "reason": (
                    f"At least one active requirement in {dimension} "
                    "remains unclear."
                ),
            }
        )

    for missing in missing_dimensions:
        score_ledger.append(
            {
                "rule": "MISSING_DIMENSION",
                "delta": 10,
                "dimension": missing.dimension,
                "reason": missing.reason,
            }
        )

    if not active_items:
        score_ledger.append(
            {
                "rule": "EMPTY_BRIEF",
                "delta": 50,
                "reason": (
                    "No active requirements are available to evaluate."
                ),
            }
        )

    initial_score = 0
    ambiguity_score = max(
        0,
        min(
            100,
            initial_score + sum(
                entry["delta"] for entry in score_ledger
            ),
        ),
    )

    return BriefAnalysisResponse(
        original_text=original_text,
        extracted_items=items,
        missing_dimensions=missing_dimensions,
        dimension_evaluations=dimension_evaluations,
        draft_brief=draft_brief,
        deliverables_checklist=deliverables_checklist,
        client_questions=questions,
        ambiguity_score=ambiguity_score,
        used_fallback=used_fallback,
        initial_score=initial_score,
        score_ledger=score_ledger,
    )
