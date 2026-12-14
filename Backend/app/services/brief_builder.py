
import re
from typing import Literal, cast

from app.schemas.brief import (
    BriefAnalysisResponse,
    ClientQuestion,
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

_CONTENT_DELIVERY_PATTERN = re.compile(
    r"\b(?:"
    r"(?:(?:client|customer|we|our team|your team|"
    r"development team|the development team)\s+"
    r"(?:will\s+)?(?:provide|supply|create|write|prepare|deliver|source)"
    r"\s+(?:(?![.!?]).){0,100}?"
    r"\b(?:copy|content|text|images?|photos?|pictures?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data)\b)"
    r"|"
    r"\b(?:copy|content|text|images?|photos?|pictures?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data)\b"
    r".{0,60}?\b(?:provided|supplied|created|written|prepared|delivered|sourced)"
    r"\s+by\s+(?:the client|client|customer|us|your team|our team|"
    r"the development team|development team)\b"
    r"|"
    r"\b(?:development team|the development team|team)\s+"
    r"(?:is|are)\s+responsible\s+for\s+"
    r"(?:sourcing|providing|supplying|creating|preparing)\s+"
    r"(?:(?![.!?]).){0,100}?"
    r"\b(?:copy|content|text|images?|photos?|pictures?|"
    r"illustrations?|graphics?|videos?|media|"
    r"product data|catalogue data|catalog data)\b"
    r"|"
    r"\bwe have (?:our )?(?:content|copy|text|images?|photos?) ready\b"
    r")",
    re.IGNORECASE,
)

_BRAND_PATTERN = re.compile(
    r"\b(?:brand(?:ing)?\s+(?:guidelines?|guide|book|identity)|"
    r"style guide|style guidelines?|typography|fonts?|logo usage|"
    r"logo guidelines?|colour palette|color palette|palette|"
    r"visual identity|look and feel|design system)\b",
    re.IGNORECASE,
)

_URGENT_PATTERN = re.compile(
    r"\b(?:asap|as soon as possible|quick delivery|fast delivery|"
    r"delivery soon|deliver soon|launch soon)\b"
    r"|\b(?:launch|live|ready|deliver\w*|finish\w*|need (?:it|this))\b"
    r"[^.!?]{0,30}\bsoon\b",
    re.IGNORECASE,
)

_ASSET_PATTERNS: dict[str, str] = {
    "written copy": r"\b(?:copy|text|content)\b",
    "images": r"\b(?:images?|photos?|photographs?|pictures?|photography)\b",
    "logo and branding": r"\b(?:logos?|branding|brand assets?)\b",
    "product data": r"\b(?:product|catalogue|catalog) data\b",
    "video and graphics": r"\b(?:videos?|graphics?|illustrations?)\b",
}

_ALL_ASSETS_PATTERN = re.compile(
    r"\ball (?:of )?(?:the )?(?:content and assets|content|assets)\b",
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
        "What is the single agreed delivery timeframe or target launch date for this project?",
    ),
    "definition_of_done": (
        "Acceptance criteria, deployment environment, and final sign-off conditions are unset.",
        "What specific acceptance criteria and deployment steps must be completed for final sign-off?",
    ),
    "design_constraints": (
        "Visual direction, brand standards, and concrete design requirements are not sufficiently specified.",
        "Which approved design references, brand guidelines, colours, typography, and layout standards should be followed?",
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
    if term in (
        "modern", "clean", "attractive",
        "user-friendly", "intuitive",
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


_DEFINITION_OF_DONE_PATTERN = re.compile(
    r"\b(?:"
    r"acceptance criteria|sign[-.]off|approved by|"
    r"client approval|client approves|"
    r"completion criteria|done when|complete when|"
    r"project is complete|project will be considered complete|"
    r"considered complete|must be met|final version|"
    r"all agreed features|feature testing|all tests pass|"
    r"tested on desktop|tested on mobile|"
    r"tested across desktop and mobile|"
    r"deployment environment|hosting environment|"
    r"deployment and handoff|"
    r"quality assurance criteria"
    r")\b",
    re.IGNORECASE,
)


def _classify_item_dimension(item: ExtractedItem) -> Dimension:
    combined = f"{item.summary} {item.source_quote}".lower()
    note = (item.clarification_note or "").lower()

    if "project-type conflict:" in note:
        return "pages_or_scope"

    if _DEFINITION_OF_DONE_PATTERN.search(combined):
        return "definition_of_done"

    ownership_evidence = bool(
        _CONTENT_OWNERSHIP_PATTERN.search(combined)
        or _CONTENT_DELIVERY_PATTERN.search(combined)
    )

    if ownership_evidence:
        return "content_ownership"

    if _BRAND_PATTERN.search(combined):
        return "design_constraints"

    if item.source_type == "clarification_answer" and item.source_question:
        question_is_design = bool(re.search(
            r"\b(?:design|visual|brand|style|palette|typography|font|layout|ui|ux)\b",
            item.source_question,
            re.IGNORECASE,
        ))
        answer_is_not_feature = not bool(re.search(
            r"\b(?:feature|workflow|payment|booking|checkout|login|authentication)\b",
            combined,
        ))
        if question_is_design and answer_is_not_feature:
            return "design_constraints"

    if _URGENT_PATTERN.search(combined) or item.category == "deadline" or re.search(
        r"\b(?:deadline|due date|delivery date|launch date|target date|"
        r"go live by|deliver by|launch by|timeline|milestone date|"
        r"quick delivery|fast delivery)\b",
        combined,
    ):
        return "deadline"

    if re.search(
        r"\b(?:modern|clean|attractive|user-friendly|intuitive|"
        r"aesthetic|visual direction|design style|reference design)\b",
        combined,
    ):
        return "design_constraints"

    if re.search(
        r"\b(?:design|visual|ui|ux|layout|colour|color|interface|"
        r"wireframe|palette|typography|font|brand guidelines|"
        r"style guide|logo usage|visual identity)\b",
        combined,
    ):
        return "design_constraints"

    if item.category == "responsibility" and re.search(
        r"\b(?:copy|content|text|images?|photos?|pictures?|"
        r"logos?|brand assets?|product data|catalogue data|"
        r"catalog data|videos?|graphics?|illustrations?)\b",
        combined,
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
    r"portfolio|team|careers?|testimonials?|doctors?)\b",
    re.IGNORECASE,
)

_STANDALONE_PAGE_PATTERN = re.compile(
    r"^\s*(?:the\s+)?"
    r"(home|about|services?|contact|faq|pricing|"
    r"product\s+detail|products?|cart|checkout|blog|"
    r"portfolio|team|careers?|testimonials?|doctors?)"
    r"\s*(?:page|screen)?\s*[.!]?\s*$",
    re.IGNORECASE,
)


def _has_multiple_named_pages(items: list[ExtractedItem]) -> bool:
    page_names: set[str] = set()

    list_context_pattern = re.compile(
        r"\b(?:pages?|screens?)\s*(?:(?:include|are|will be)\b|:)"
        r"|\b(?:include|including|consisting of)\b",
        re.IGNORECASE,
    )

    for item in items:
        if item.status != "Confirmed":
            continue

        if item.category != "deliverable":
            continue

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


def _assets_in(text: str) -> set[str]:
    return {
        name for name, pattern in _ASSET_PATTERNS.items()
        if re.search(pattern, text, re.IGNORECASE)
    }


def _content_ownership_status(
    items: list[ExtractedItem],
) -> tuple[list[str], list[ExtractedItem], bool]:
    covered: set[str] = set()
    mentioned: set[str] = set()
    sources: list[ExtractedItem] = []
    blanket = False
    unclear = False

    for item in items:
        if item.resolved_by:
            continue

        is_clarification = item.source_type == "clarification_answer"

        if item.linked_requirement_id and not is_clarification:
            continue

        combined_text = " ".join(
            part for part in (
                item.source_quote,
                item.summary,
                item.clarification_note or "",
            ) if part
        )
        is_ownership = _classify_item_dimension(item) == "content_ownership"

        if is_ownership:
            mentioned |= _assets_in(combined_text)

        if item.status != "Confirmed":
            if is_ownership:
                unclear = True
            continue

        if item.category == "feature" and not is_clarification:
            continue

        matched_clause = False
        clauses = re.split(
            r"[.!?;]|\b(?:but|while|although|however)\b",
            combined_text,
            flags=re.IGNORECASE,
        )

        for clause in clauses:
            has_ownership_language = bool(
                _CONTENT_OWNERSHIP_PATTERN.search(clause)
                or _CONTENT_DELIVERY_PATTERN.search(clause)
            )

            clarification_evidence = (
                is_clarification
                and is_ownership
                and bool(_assets_in(clause))
                and bool(re.search(
                    r"\b(?:provide|provided|supply|supplied|create|created|"
                    r"write|written|source|sourced|license[sd]?|licensed|"
                    r"stock|royalty[- ]free|third[- ]party|purchase[sd]?|"
                    r"responsible for|handle|handles|handling)\b",
                    clause,
                    re.IGNORECASE,
                ))
            )

            if has_ownership_language or clarification_evidence:
                matched_clause = True
                clause_assets = _assets_in(clause)

                if not clause_assets and is_ownership:
                    clause_assets = _assets_in(combined_text)

                covered |= clause_assets
                blanket = blanket or bool(_ALL_ASSETS_PATTERN.search(clause))

        if matched_clause and item not in sources:
            sources.append(item)

    required: set[str] = set()

    if not blanket:
        required = ({"written copy", "images"} | mentioned) - covered

    gaps = [name for name in _ASSET_PATTERNS if name in required]
    settled = bool(sources) and not gaps and not unclear

    return gaps, sources, settled


def _design_constraints_are_satisfied(
    items: list[ExtractedItem],
) -> bool:
    eligible = [
        item for item in items
        if not item.resolved_by
        and (
            not item.linked_requirement_id
            or item.source_type == "clarification_answer"
        )
        and item.status == "Confirmed"
        and _classify_item_dimension(item) == "design_constraints"
    ]

    if not eligible:
        return False

    text = " ".join(
        f"{item.summary} {item.source_quote}"
        for item in eligible
    ).lower()

    strong_reference = bool(re.search(
        r"\b(?:brand guidelines|brand guide|style guide|"
        r"design system|approved wireframe|reference design|"
        r"reference website|reference site|design specifications)\b",
        text,
    ))

    has_palette = bool(re.search(
        r"\b(?:colour palette|color palette|brand colours|brand colors|"
        r"hex colours|hex colors)\b",
        text,
    ))

    has_typography = bool(re.search(
        r"\b(?:typography|font family|font style|specified fonts?)\b",
        text,
    ))

    return strong_reference or (has_palette and has_typography)


def _dimension_is_satisfied(
    dimension: str,
    items: list[ExtractedItem],
) -> bool:
    if dimension == "content_ownership":
        return _content_ownership_status(items)[2]

    if dimension == "design_constraints":
        return _design_constraints_are_satisfied(items)

    eligible = [
        item for item in items
        if not item.resolved_by
        and (
            not item.linked_requirement_id
            or item.source_type == "clarification_answer"
        )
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
            if item.category != "feature":
                continue

            has_action = bool(re.search(
                r"\b(?:"
                r"book|booking|schedule|cancel|reschedule|"
                r"pay|payment|purchase|checkout|register|"
                r"login|log in|sign in|"
                r"search|filter|track|upload|download|"
                r"send|receive|create|update|delete|"
                r"manage|view|submit|"
                r"should be able to|must be able to|"
                r"can"
                r")\b",
                text,
                re.IGNORECASE,
            ))

            if has_action:
                return True

        elif dimension == "deadline":
            if (
                (
                    item.category == "deadline"
                    or item.source_type == "clarification_answer"
                )
                and (
                    _DATE_PATTERN.search(text)
                    or _DURATION_PATTERN.search(text)
                )
            ):
                return True

        elif dimension == "definition_of_done":
            if _DEFINITION_OF_DONE_PATTERN.search(text):
                return True

    return False


def _extract_page_list(items: list[ExtractedItem]) -> str | None:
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
            "What is the single agreed delivery timeframe or target "
            "launch date for this project?"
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
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _make_client_question(
    *,
    priority: int,
    dimension: Dimension,
    topic: str,
    question: str,
) -> ClientQuestion:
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
    candidates: list[
        tuple[int, int, Dimension, str, str]
    ] = []

    seen_topics: set[str] = set()
    deadline_question_added = False

    for index, item in enumerate(active_items):
        if item.status != "Unclear":
            continue

        dimension = _classify_item_dimension(item)

        if dimension == "deadline":
            if deadline_question_added:
                continue

            deadline_question_added = True
            topic = "Project delivery date"
            question = (
                "What is the single agreed delivery timeframe or target "
                "launch date for this project?"
            )
        else:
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

        default_question = DIMENSION_DEFAULTS[dimension][1]

        if dimension == "content_ownership":
            gaps, sources, _settled = _content_ownership_status(active_items)

            if sources and gaps:
                default_question = (
                    f"Who will provide the {', '.join(gaps)}: "
                    "your team or the development team?"
                )

        topic = {
            "pages_or_scope": "Project scope boundaries",
            "core_features": "Core feature workflows",
            "content_ownership": "Content and asset ownership",
            "deadline": "Project delivery date",
            "definition_of_done": "Acceptance and sign-off criteria",
            "design_constraints": "Visual design constraints",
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
    items = enforce_vague_term_rules(verified_items)

    active_items = [
        item for item in items
        if not item.resolved_by
        and (
            not item.linked_requirement_id
            or item.source_type == "clarification_answer"
        )
    ]

    all_dimensions = list(DIMENSION_DEFAULTS)

    confirmed_by_dim: dict[str, list[ExtractedItem]] = {
        dimension: [] for dimension in all_dimensions
    }

    unclear_by_dim: dict[str, list[ExtractedItem]] = {
        dimension: [] for dimension in all_dimensions
    }

    for item in active_items:
        dimension = _classify_item_dimension(item)

        if item.status == "Confirmed":
            confirmed_by_dim[dimension].append(item)
        else:
            unclear_by_dim[dimension].append(item)

    missing_dimensions: list[MissingDimension] = []
    dimension_evaluations: list[DimensionEvaluation] = []
    draft_brief: dict[str, str] = {}

    for dimension, (default_reason, _) in DIMENSION_DEFAULTS.items():
        missing_reason = default_reason
        confirmed_items = confirmed_by_dim[dimension]
        unclear_items = unclear_by_dim[dimension]

        ownership_sources: list[ExtractedItem] = []
        ownership_pending: list[str] = []

        if dimension == "content_ownership":
            gaps, ownership_sources, _settled = _content_ownership_status(items)
            ownership_pending = (
                [f"ownership of {gap}" for gap in gaps]
                or _unique_summaries(unclear_items)
            )

            if ownership_sources and gaps:
                missing_reason = (
                    f"Ownership is not yet confirmed for: {', '.join(gaps)}."
                )

        if dimension == "pages_or_scope":
            confirmed_text = _build_scope_summary(confirmed_items)
        else:
            confirmed_text = "; ".join(_unique_summaries(confirmed_items))

        evaluation_items = (
            items if dimension == "content_ownership" else active_items
        )

        satisfied = (
            _dimension_is_satisfied(dimension, evaluation_items)
            and not _has_blocking_conflict(dimension, items)
        )

        mentioned_items = confirmed_items + unclear_items + ownership_sources
        mentioned = bool(mentioned_items)

        evidence = list(dict.fromkeys(
            evidence_text
            for item in mentioned_items
            for evidence_text in (
                item.source_quote.strip(),
                (item.clarification_note or "").strip(),
            )
            if evidence_text
        ))

        if satisfied:
            evaluation_reason = (
                "Explicit, confirmed evidence sufficiently specifies this dimension."
            )

            if ownership_sources:
                confirmed_text = "; ".join(
                    _unique_summaries(confirmed_items + ownership_sources)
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
                    dimension=cast(Dimension, dimension),
                    reason=missing_reason,
                )
            )

            if ownership_sources:
                draft_brief[dimension] = (
                    "Confirmed: "
                    + "; ".join(_unique_summaries(ownership_sources))
                    + ". Still to be confirmed: "
                    + "; ".join(ownership_pending)
                )
            else:
                mentioned_summaries = _unique_summaries(mentioned_items)

                draft_brief[dimension] = (
                    "To be confirmed. Mentioned: "
                    + "; ".join(mentioned_summaries[:3])
                )

        else:
            evaluation_reason = missing_reason

            missing_dimensions.append(
                MissingDimension(
                    dimension=cast(Dimension, dimension),
                    reason=missing_reason,
                )
            )

            draft_brief[dimension] = "To be confirmed"

        dimension_evaluations.append(
            DimensionEvaluation(
                dimension=cast(Dimension, dimension),
                mentioned=mentioned,
                sufficiently_specified=satisfied,
                reason=evaluation_reason,
                evidence=evidence,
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

    unclear_dimensions_added: set[str] = set()

    for item in active_items:
        if item.status != "Unclear":
            continue

        dimension = _classify_item_dimension(item)

        if dimension in unclear_dimensions_added:
            continue

        deliverables_checklist.append(
            _clarification_action(item)
        )
        unclear_dimensions_added.add(dimension)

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
        "design_constraints": (
            "Confirm approved visual references and concrete design standards"
        ),
    }

    for missing in missing_dimensions:
        dimension = missing.dimension

        if dimension in unclear_dimensions_added:
            continue

        action = missing_actions[dimension]

        if action not in deliverables_checklist:
            deliverables_checklist.append(action)

    score_ledger = []

    missing_names = {
        missing.dimension for missing in missing_dimensions
    }

    for missing in missing_dimensions:
        score_ledger.append(
            {
                "rule": "MISSING_DIMENSION",
                "delta": 10,
                "dimension": missing.dimension,
                "reason": missing.reason,
            }
        )

    all_scored_dimensions = {
        "pages_or_scope",
        "core_features",
        "content_ownership",
        "deadline",
        "definition_of_done",
        "design_constraints",
    }

    unclear_dimensions = {
        _classify_item_dimension(item)
        for item in active_items
        if item.status == "Unclear"
    }

    for dimension in sorted(
        (unclear_dimensions & all_scored_dimensions) - missing_names
    ):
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
