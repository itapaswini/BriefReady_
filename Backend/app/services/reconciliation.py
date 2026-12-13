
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


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", value.casefold()).strip()


def _question_dimension(question: str) -> str | None:
    text = _normalise(question)

    patterns = {
        "pages_or_scope": (
            r"\bpages?\b",
            r"\bscreens?\b",
            r"\bscope\b",
            r"\bdeliverables?\b",
            r"\bmodules?\b",
            r"\bsections?\b",
            r"\bcatalog(?:ue)?\b",
            r"\bplatform\b",
        ),
        "core_features": (
            r"\bfeatures?\b",
            r"\bfunctional(?:ity)?\b",
            r"\bintegrat(?:ion|e)\b",
            r"\bworkflow\b",
            r"\bbooking\b",
            r"\bpayment\b",
            r"\bform\b",
            r"\bnotifications?\b",
            r"\btracking\b",
            r"\baccounts?\b",
        ),
        "content_ownership": (
            r"\bcontent\b",
            r"\bcopy\b",
            r"\bimages?\b",
            r"\bphotos?\b",
            r"\bassets?\b",
            r"\bownership\b",
            r"\bprovide\b",
        ),
        "deadline": (
            r"\bdeadline\b",
            r"\bwhen\b",
            r"\bdate\b",
            r"\blaunch\b",
            r"\btimeline\b",
            r"\bmilestone\b",
        ),
        "definition_of_done": (
            r"\bacceptance\b",
            r"\bsign[- ]?off\b",
            r"\btesting\b",
            r"\bcompletion\b",
            r"\bdeployment\b",
        ),
        "design_constraints": (
            r"\bdesign\b",
            r"\bvisual\b",
            r"\bstyle\b",
            r"\bbrand(?:ing)?\b",
            r"\bguidelines?\b",
            r"\bpalette\b",
            r"\btypography\b",
            r"\bfonts?\b",
            r"\blogo usage\b",
            r"\bcolour\b",
            r"\bcolor\b",
        ),
    }

    for dimension, dimension_patterns in patterns.items():
        if any(re.search(pattern, text) for pattern in dimension_patterns):
            return dimension

    return None


_IGNORED_QUESTION_WORDS = {
    "the", "and", "for", "with", "from",
    "that", "this", "what", "when", "which",
    "you", "your", "can", "does", "should",
    "have", "need", "will", "would", "could",
    "how", "many", "much", "about", "please",
    "tell", "confirm", "provide", "specify",
    "clarify", "client", "requirement",
    "details", "detail", "exactly",
}


def _meaningful_terms(value: str) -> set[str]:
    return (
        set(re.findall(r"\b[a-z0-9]+\b", _normalise(value)))
        - _IGNORED_QUESTION_WORDS
    )


def _question_addresses_item(
    question: str,
    item: ExtractedItem,
    allow_dimension_fallback: bool = False,
) -> bool:
    question_terms = _meaningful_terms(question)
    item_terms = _meaningful_terms(
        f"{item.source_quote} {item.summary}"
    )

    if question_terms.intersection(item_terms):
        return True

    question_dimension = _question_dimension(question)

    if question_dimension is None:
        return False

    item_dimension = _classify_item_dimension(item)

    return (
        allow_dimension_fallback
        and question_dimension == item_dimension
    )


def _project_type(text: str) -> str | None:
    text = text.casefold()

    app_pattern = (
        r"\bmobile app\b|"
        r"\bmobile application\b|"
        r"\bfitness app\b|"
        r"\bandroid app\b|"
        r"\bios app\b"
    )

    website_pattern = (
        r"\bwebsite\b|"
        r"\bweb site\b|"
        r"\bweb application\b"
    )

    has_app = bool(re.search(app_pattern, text))
    has_website = bool(re.search(website_pattern, text))

    if has_app and not has_website:
        return "app"

    if has_website and not has_app:
        return "website"

    return None


def _asset_types(text: str) -> set[str]:
    text = text.casefold()
    assets: set[str] = set()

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
    text = text.casefold()

    client_patterns = (
        r"\bwe will provide\b",
        r"\bwe provide\b",
        r"\bclient will provide\b",
        r"\bclient provides\b",
        r"\bprovided by the client\b",
        r"\bclient is responsible\b",
    )

    team_patterns = (
        r"\bdevelopment team\b",
        r"\bdevelopers? will\b",
        r"\bteam will\b",
        r"\bteam should\b",
        r"\bprovided by the development team\b",
        r"\bteam is responsible\b",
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
    original_type = _project_type(original_text)

    if original_type is None:
        return items

    opposite_type = (
        "website" if original_type == "app" else "app"
    )

    updated: list[ExtractedItem] = []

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
                    "Confirm the intended deliverable."
                ),
            )

        updated.append(item)

    return updated


def _flag_ownership_conflicts(
    items: list[ExtractedItem],
) -> list[ExtractedItem]:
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

    updated: list[ExtractedItem] = []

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


def _verify_answer_items(
    answer_text: str,
    question: str,
    answer_index: int,
) -> list[ExtractedItem]:
    extracted_items = extract_requirements(answer_text)

    verified_items = verify_extracted_items(
        extracted_items,
        answer_text,
    )

    verified_items = enforce_vague_term_rules(
        verified_items
    )

    answer_items: list[ExtractedItem] = []

    for item_index, item in enumerate(
        verified_items,
        start=1,
    ):
        answer_item = item.model_copy(
            update={
                "id": f"clarification-{answer_index}-{item_index}",
                "source_type": "clarification_answer",
                "source_question": question,
                "linked_requirement_id": None,
            }
        )

        answer_items.append(answer_item)

    return answer_items


def _candidate_matches_dimension(
    candidate: ExtractedItem,
    expected_dimension: str,
    question_dimension: str | None,
) -> bool:
    actual_dimension = _classify_item_dimension(candidate)

    if actual_dimension == expected_dimension:
        return True

    if question_dimension != expected_dimension:
        return False

    evidence = (
        f"{candidate.summary} {candidate.source_quote}"
    ).casefold()

    if expected_dimension == "design_constraints":
        return bool(re.search(
            r"\b(?:brand|branding|guidelines?|style guide|design|visual|"
            r"palette|typography|fonts?|logo usage|look and feel|"
            r"colour|color|layout|interface|ui|ux)\b",
            evidence,
        ))

    if expected_dimension == "content_ownership":
        has_asset = bool(re.search(
            r"\b(?:copy|content|text|images?|photos?|photographs?|"
            r"pictures?|logos?|branding|assets?|graphics?|videos?)\b",
            evidence,
        ))

        has_sourcing_or_assignment = bool(re.search(
            r"\b(?:provide[sd]?|supply|supplie[sd]|create[sd]?|write|"
            r"written|source[sd]?|license[sd]?|licensed|stock|"
            r"royalty[- ]free|third[- ]party|purchase[sd]?)\b",
            evidence,
        ))

        return has_asset and has_sourcing_or_assignment

    return False


def _append_answer_evidence(
    original_item: ExtractedItem,
    candidate: ExtractedItem,
) -> list[str]:
    evidence = list(original_item.answer_evidence)

    new_evidence = (
        candidate.source_quote.strip()
        or candidate.summary.strip()
    )

    if new_evidence and new_evidence not in evidence:
        evidence.append(new_evidence)

    return evidence


def _apply_clarification(
    original_item: ExtractedItem,
    candidate: ExtractedItem,
    operation: str,
) -> ExtractedItem:
    """
    Apply a verified clarification to its targeted original requirement.

    RESOLVE:
        Confirms an unclear requirement without replacing its summary.

    UPDATE:
        Updates the requirement summary while retaining the original
        source quotation and recording the clarification evidence.

    ADD:
        Is handled separately and never modifies an original requirement.
    """

    answer_evidence = _append_answer_evidence(
        original_item,
        candidate,
    )

    if operation == "UPDATE":
        previous_summary = original_item.summary

        note = (
            "Updated by client clarification: "
            f"{candidate.summary}. "
            f"Previous requirement: {previous_summary}"
        )

        return original_item.model_copy(
            update={
                "summary": candidate.summary,
                "status": "Confirmed",
                "resolved_by": candidate.id,
                "clarification_note": note,
                "answer_evidence": answer_evidence,
            }
        )

    return original_item.model_copy(
        update={
            "status": "Confirmed",
            "resolved_by": candidate.id,
            "clarification_note": (
                "Resolved by client clarification: "
                f"{candidate.summary}"
            ),
            "answer_evidence": answer_evidence,
        }
    )


def _resolve_original_requirements(
    original_items: list[ExtractedItem],
    answers: list,
    answers_by_index: dict[int, list[ExtractedItem]],
) -> tuple[list[ExtractedItem], list[ExtractedItem]]:
    """
    Reconcile original requirements with verified client answers.

    RESOLVE and UPDATE can target existing requirements.
    ADD remains an independent clarification requirement.

    Explicit requirement IDs take precedence over question matching.
    Original source quotations are never replaced.
    """

    reconciled_originals: list[ExtractedItem] = []
    linked_answers: dict[str, ExtractedItem] = {}

    unclear_originals = [
        item
        for item in original_items
        if item.status == "Unclear"
        and not item.resolved_by
    ]

    dimension_counts: dict[str, int] = {}

    for item in unclear_originals:
        dimension = _classify_item_dimension(item)

        dimension_counts[dimension] = (
            dimension_counts.get(dimension, 0) + 1
        )

    for original_item in original_items:
        resolved_item = original_item

        for answer_index, answer in enumerate(
            answers,
            start=1,
        ):
            operation = (
                getattr(answer, "operation", None)
                or "RESOLVE"
            )

            # ADD must never resolve or update an existing requirement.
            if operation == "ADD":
                continue

            requested_requirement_id = getattr(
                answer,
                "requirement_id",
                None,
            )

            # An explicit ID cannot be redirected to another item.
            if (
                requested_requirement_id
                and requested_requirement_id != original_item.id
            ):
                continue

            # RESOLVE applies only to unresolved original requirements.
            # UPDATE may also target an already confirmed requirement.
            if operation == "RESOLVE":
                if (
                    original_item.status != "Unclear"
                    or original_item.resolved_by
                ):
                    continue

            elif operation == "UPDATE":
                if original_item.resolved_by:
                    continue

            else:
                continue

            original_dimension = _classify_item_dimension(
                original_item
            )

            question_dimension = _question_dimension(
                answer.question
            )

            if (
                question_dimension is not None
                and question_dimension != original_dimension
            ):
                continue

            allow_dimension_fallback = (
                dimension_counts.get(original_dimension, 0) == 1
            )

            if requested_requirement_id:
                question_matches = (
                    requested_requirement_id == original_item.id
                )
            else:
                question_matches = _question_addresses_item(
                    answer.question,
                    original_item,
                    allow_dimension_fallback=allow_dimension_fallback,
                )

            if not question_matches:
                continue

            candidates = answers_by_index.get(
                answer_index,
                [],
            )

            matched_candidate = None

            for candidate in candidates:
                if candidate.status != "Confirmed":
                    continue

                if not _candidate_matches_dimension(
                    candidate,
                    original_dimension,
                    question_dimension,
                ):
                    continue

                checked_candidate = enforce_vague_term_rules(
                    [candidate]
                )[0]

                if checked_candidate.status != "Confirmed":
                    continue

                matched_candidate = checked_candidate
                break

            if matched_candidate is None:
                continue

            resolved_item = _apply_clarification(
                original_item=resolved_item,
                candidate=matched_candidate,
                operation=operation,
            )

            linked_answers[matched_candidate.id] = (
                matched_candidate.model_copy(
                    update={
                        "linked_requirement_id": original_item.id,
                    }
                )
            )

            # Only one answer is applied to a given original requirement
            # during this reconciliation request.
            break

        reconciled_originals.append(resolved_item)

    reconciled_answers: list[ExtractedItem] = []

    for answer_items in answers_by_index.values():
        for item in answer_items:
            reconciled_answers.append(
                linked_answers.get(item.id, item)
            )

    return reconciled_originals, reconciled_answers


def reconcile_client_answers(
    payload: ReconcileRequest,
) -> ReconcileResponse:
    """
    Extract, verify, reconcile and preserve clarification evidence.

    Original source quotations remain unchanged.
    RESOLVE and UPDATE are linked to their original requirements.
    ADD records remain independent requirements.
    """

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

    # 2. Extract and verify each answer independently.
    clarification_items: list[ExtractedItem] = []
    answers_by_index: dict[int, list[ExtractedItem]] = {}

    for answer_index, answer in enumerate(
        payload.answers,
        start=1,
    ):
        current_items = _verify_answer_items(
            answer_text=answer.answer,
            question=answer.question,
            answer_index=answer_index,
        )

        answers_by_index[answer_index] = current_items
        clarification_items.extend(current_items)

    # 3. Detect contradictions across original and answer evidence.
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

    # Rebuild answer groups after conflict checks.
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

    # 4. Resolve or update matching original requirements.
    (
        reconciled_original_items,
        clarification_items,
    ) = _resolve_original_requirements(
        original_items=verified_original_items,
        answers=payload.answers,
        answers_by_index=answers_by_index,
    )

    # 5. Preserve both original and clarification records.
    combined_items = (
        reconciled_original_items + clarification_items
    )

    # 6. Rebuild the revised brief.
    revised_analysis = build_brief_response(
        original_text=original_text,
        verified_items=combined_items,
        used_fallback=False,
    )

    resolved_count = sum(
        1
        for item in reconciled_original_items
        if item.resolved_by
    )

    linked_count = sum(
        1
        for item in clarification_items
        if item.linked_requirement_id
    )

    added_count = sum(
        1
        for item in clarification_items
        if not item.linked_requirement_id
    )

    logger.info(
        "reconciliation_completed answers=%d "
        "original_items=%d clarification_items=%d "
        "resolved_items=%d linked_answers=%d added_items=%d",
        len(payload.answers),
        len(reconciled_original_items),
        len(clarification_items),
        resolved_count,
        linked_count,
        added_count,
    )

    return ReconcileResponse(
        revised_analysis=revised_analysis,
        added_items=clarification_items,
        answered_questions=len(payload.answers),
    )
