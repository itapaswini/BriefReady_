
import logging
import re

from app.schemas.brief import (
    ExtractedItem,
    ReconcileRequest,
    ReconcileResponse,
)
from app.services.extraction import extract_requirements
from app.services.verification import verify_extracted_items
from app.services.brief_builder import (
    build_brief_response,
    _classify_item_dimension,
    enforce_vague_term_rules,
)

logger = logging.getLogger("briefready.reconciliation")


def _question_addresses_item(
    question: str,
    item: ExtractedItem,
) -> bool:
    question_text = question.casefold()

    ignored_words = {
        "the", "and", "for", "with", "from",
        "that", "this", "what", "when", "which",
        "you", "your", "can", "does", "should",
        "have", "need", "launch", "date",
    }

    terms = set(
        re.findall(
            r"\b[a-z0-9]+\b",
            f"{item.source_quote} {item.summary}".casefold(),
        )
    )

    meaningful_terms = terms - ignored_words

    return any(
        re.search(rf"\b{re.escape(term)}\b", question_text)
        for term in meaningful_terms
    )


def _project_type(text: str) -> str | None:
    """Identify an explicitly mentioned app or website project."""

    text = text.casefold()

    app_pattern = (
        r"\bmobile app\b|\bmobile application\b|"
        r"\bfitness app\b|\bandroid app\b|\bios app\b"
    )

    website_pattern = (
        r"\bwebsite\b|\bweb site\b|\bweb application\b"
    )

    has_app = bool(re.search(app_pattern, text))
    has_website = bool(re.search(website_pattern, text))

    if has_app and not has_website:
        return "app"

    if has_website and not has_app:
        return "website"

    return None


def _asset_types(text: str) -> set[str]:
    """Identify asset types mentioned in a responsibility statement."""

    text = text.casefold()
    assets = set()

    if re.search(
        r"\b(copy|text|written content|website content)\b",
        text,
    ):
        assets.add("written content")

    if re.search(
        r"\b(images?|photos?|photographs?|pictures?)\b",
        text,
    ):
        assets.add("images")

    if re.search(r"\blogos?\b", text):
        assets.add("logo")

    return assets


def _responsible_party(text: str) -> str | None:
    """Identify an explicitly assigned responsibility."""

    text = text.casefold()

    client_patterns = (
        r"\bwe will provide\b",
        r"\bwe provide\b",
        r"\bclient will provide\b",
        r"\bclient provides\b",
        r"\bprovided by the client\b",
    )

    team_patterns = (
        r"\bdevelopment team\b",
        r"\bdevelopers? will\b",
        r"\bteam will\b",
        r"\bteam should\b",
        r"\bprovided by the development team\b",
    )

    is_client = any(
        re.search(pattern, text)
        for pattern in client_patterns
    )

    is_team = any(
        re.search(pattern, text)
        for pattern in team_patterns
    )

    if is_client and not is_team:
        return "client"

    if is_team and not is_client:
        return "development team"

    return None


def _add_note(
    item: ExtractedItem,
    note: str,
) -> ExtractedItem:
    """Mark an item unclear while preserving existing notes."""

    existing = item.clarification_note or ""

    if note in existing:
        return item

    combined_note = (
        f"{existing} | {note}"
        if existing
        else note
    )

    return item.model_copy(
        update={
            "status": "Unclear",
            "clarification_note": combined_note,
        }
    )


def _flag_project_type_mismatch(
    items: list[ExtractedItem],
    original_text: str,
) -> list[ExtractedItem]:
    """Flag clarification evidence that changes the project type."""

    original_type = _project_type(original_text)

    if original_type is None:
        return items

    opposite_type = (
        "website" if original_type == "app" else "app"
    )

    updated = []

    for item in items:
        if item.source_type != "clarification_answer":
            updated.append(item)
            continue

        evidence = f"{item.summary} {item.source_quote}"
        detected_type = _project_type(evidence)

        if detected_type == opposite_type:
            item = _add_note(
                item,
                (
                    f"Project-type conflict: the original request "
                    f"describes an {original_type}, but this "
                    f"clarification introduces a {opposite_type}. "
                    f"Confirm the intended deliverable."
                ),
            )

        updated.append(item)

    return updated


def _flag_ownership_conflicts(
    items: list[ExtractedItem],
) -> list[ExtractedItem]:
    """Flag assets assigned to both the client and development team."""

    assignments: dict[str, dict[str, set[int]]] = {}

    for index, item in enumerate(items):
        evidence = f"{item.summary} {item.source_quote}"
        party = _responsible_party(evidence)

        if party is None:
            continue

        for asset in _asset_types(evidence):
            assignments.setdefault(
                asset,
                {
                    "client": set(),
                    "development team": set(),
                },
            )[party].add(index)

    conflicting_indexes: dict[int, set[str]] = {}

    for asset, parties in assignments.items():
        client_indexes = parties["client"]
        team_indexes = parties["development team"]

        if client_indexes and team_indexes:
            for index in client_indexes | team_indexes:
                conflicting_indexes.setdefault(
                    index,
                    set(),
                ).add(asset)

    updated = []

    for index, item in enumerate(items):
        conflicts = conflicting_indexes.get(index)

        if conflicts:
            asset_names = ", ".join(sorted(conflicts))

            item = _add_note(
                item,
                (
                    "Conflicting ownership: the client and "
                    "development team are both assigned "
                    f"responsibility for {asset_names}. "
                    "Confirm who owns this responsibility."
                ),
            )

        updated.append(item)

    return updated


def reconcile_client_answers(
    payload: ReconcileRequest,
) -> ReconcileResponse:
    """Extract, verify, check contradictions and reconcile answers."""

    original_text = payload.original_text

    # 1. Extract and verify the original request.
    original_items = extract_requirements(original_text)

    verified_original_items = verify_extracted_items(
        original_items,
        original_text,
    )

    verified_original_items = enforce_vague_term_rules(
        verified_original_items
    )

    # 2. Extract and independently verify each clarification answer.
    clarification_items: list[ExtractedItem] = []
    answers_by_index: dict[int, list[ExtractedItem]] = {}

    for answer_index, answer in enumerate(
        payload.answers,
        start=1,
    ):
        extracted_items = extract_requirements(answer.answer)

        verified_items = verify_extracted_items(
            extracted_items,
            answer.answer,
        )

        current_answer_items = []

        for item_index, item in enumerate(
            verified_items,
            start=1,
        ):
            clarification_item = item.model_copy(
                update={
                    "id": (
                        f"clarification-{answer_index}-{item_index}"
                    ),
                    "source_type": "clarification_answer",
                    "source_question": answer.question,
                }
            )

            current_answer_items.append(clarification_item)
            clarification_items.append(clarification_item)

        answers_by_index[answer_index] = current_answer_items

    # 3. Detect project-type and ownership contradictions.
    all_items = (
        verified_original_items + clarification_items
    )

    all_items = _flag_project_type_mismatch(
        all_items,
        original_text,
    )

    all_items = _flag_ownership_conflicts(all_items)

    verified_original_items = [
        item
        for item in all_items
        if item.source_type == "original_request"
    ]

    clarification_items = [
        item
        for item in all_items
        if item.source_type == "clarification_answer"
    ]

    # Rebuild answer groups using the updated clarification items.
    answers_by_index = {
        answer_index: [
            item
            for item in clarification_items
            if item.id.startswith(
                f"clarification-{answer_index}-"
            )
        ]
        for answer_index in range(
            1,
            len(payload.answers) + 1,
        )
    }

    # 4. Resolve original unclear requirements only when the
    # clarification is confirmed and has no detected conflict.
    reconciled_original_items = []

    for original_item in verified_original_items:
        resolved_item = original_item

        if original_item.status == "Unclear":
            for answer_index, answer in enumerate(
                payload.answers,
                start=1,
            ):
                if not _question_addresses_item(
                    answer.question,
                    original_item,
                ):
                    continue

                candidates = answers_by_index.get(
                    answer_index,
                    [],
                )

                for candidate in candidates:
                    if candidate.status != "Confirmed":
                        continue

                    if (
                        _classify_item_dimension(candidate)
                        != _classify_item_dimension(original_item)
                    ):
                        continue

                    checked_candidate = enforce_vague_term_rules(
                        [candidate]
                    )[0]

                    if checked_candidate.status != "Confirmed":
                        continue

                    resolved_item = original_item.model_copy(
                        update={
                            "status": "Confirmed",
                            "resolved_by": candidate.id,
                            "clarification_note": (
                                "Resolved by client clarification: "
                                f"{candidate.summary}"
                            ),
                        }
                    )
                    break

                if resolved_item.resolved_by:
                    break

        reconciled_original_items.append(resolved_item)

    # 5. Preserve original and clarification evidence.
    combined_items = (
        reconciled_original_items + clarification_items
    )

    # 6. Build the revised report.
    revised_analysis = build_brief_response(
        original_text=original_text,
        verified_items=combined_items,
        used_fallback=False,
    )

    logger.info(
        "reconciliation_completed answers=%d original_items=%d "
        "clarification_items=%d resolved_items=%d",
        len(payload.answers),
        len(reconciled_original_items),
        len(clarification_items),
        sum(
            1
            for item in reconciled_original_items
            if item.resolved_by
        ),
    )

    return ReconcileResponse(
        revised_analysis=revised_analysis,
        added_items=clarification_items,
        answered_questions=len(payload.answers),
    )
