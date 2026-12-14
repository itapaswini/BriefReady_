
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
            r"\bpages?\b", r"\bscreens?\b", r"\bscope\b",
            r"\bdeliverables?\b", r"\bmodules?\b",
            r"\bsections?\b", r"\bcatalog(?:ue)?\b",
            r"\bplatform\b",
        ),
        "core_features": (
            r"\bfeatures?\b", r"\bfunctional(?:ity)?\b",
            r"\bintegrat(?:ion|e)\b", r"\bworkflow\b",
            r"\bbooking\b", r"\bpayment\b", r"\bform\b",
            r"\bnotifications?\b", r"\btracking\b",
            r"\baccounts?\b",
        ),
        "content_ownership": (
            r"\bcontent\b", r"\bcopy\b", r"\bimages?\b",
            r"\bphotos?\b", r"\bassets?\b",
            r"\bownership\b", r"\bprovide\b",
        ),
        "deadline": (
            r"\bdeadline\b", r"\bwhen\b", r"\bdate\b",
            r"\blaunch\b", r"\btimeline\b", r"\bmilestone\b",
        ),
        "definition_of_done": (
            r"\bacceptance\b", r"\bsign[- ]?off\b",
            r"\btesting\b", r"\bcompletion\b",
            r"\bdeployment\b", r"\bcomplete\b",
            r"\bcriteria\b",
        ),
        "design_constraints": (
            r"\bdesign\b", r"\bvisual\b", r"\bstyle\b",
            r"\bbrand(?:ing)?\b", r"\bguidelines?\b",
            r"\bpalette\b", r"\btypography\b", r"\bfonts?\b",
            r"\blogo usage\b", r"\bcolour\b", r"\bcolor\b",
        ),
    }

    for dimension, dimension_patterns in patterns.items():
        if any(re.search(pattern, text) for pattern in dimension_patterns):
            return dimension

    return None


_IGNORED_QUESTION_WORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "what", "when", "which", "you", "your", "can", "does",
    "should", "have", "need", "will", "would", "could",
    "how", "many", "much", "about", "please", "tell",
    "confirm", "provide", "specify", "clarify", "client",
    "requirement", "details", "detail", "exactly",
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

    has_app = bool(re.search(
        r"\bmobile app\b|\bmobile application\b|\bfitness app\b|"
        r"\bandroid app\b|\bios app\b",
        text,
    ))

    has_website = bool(re.search(
        r"\bwebsite\b|\bweb site\b|\bweb application\b",
        text,
    ))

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

    if re.search(r"\b(images?|photos?|photographs?|pictures?)\b", text):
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

    is_client = any(re.search(p, text) for p in client_patterns)
    is_team = any(re.search(p, text) for p in team_patterns)

    if is_client and not is_team:
        return "client"

    if is_team and not is_client:
        return "development team"

    return None


def _add_note(item: ExtractedItem, note: str) -> ExtractedItem:
    existing = item.clarification_note or ""

    if note in existing:
        return item

    combined_note = f"{existing} | {note}" if existing else note

    return item.model_copy(
        update={
            "status": "Unclear",
            "clarification_note": combined_note,
        }
    )


def _ownership_evidence(item: ExtractedItem) -> str:
    note = item.clarification_note or ""

    if (
        item.source_type == "original_request"
        and item.resolved_by
        and note.startswith("Updated by client clarification:")
    ):
        return item.summary

    return f"{item.summary} {item.source_quote}"


def _flag_project_type_mismatch(
    items: list[ExtractedItem],
    original_text: str,
) -> list[ExtractedItem]:
    original_type = _project_type(original_text)

    if original_type is None:
        return items

    opposite_type = "website" if original_type == "app" else "app"
    updated: list[ExtractedItem] = []

    for item in items:
        if item.source_type != "clarification_answer":
            updated.append(item)
            continue

        detected_type = _project_type(
            f"{item.summary} {item.source_quote}"
        )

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
        evidence = _ownership_evidence(item)
        party = _responsible_party(evidence)

        if party is None:
            continue

        for asset in _asset_types(evidence):
            assignments.setdefault(
                asset,
                {"client": set(), "development team": set()},
            )[party].add(index)

    conflicting_indexes: dict[int, set[str]] = {}

    for asset, parties in assignments.items():
        client_indexes = parties["client"]
        team_indexes = parties["development team"]

        if client_indexes and team_indexes:
            for index in client_indexes | team_indexes:
                conflicting_indexes.setdefault(index, set()).add(asset)

    updated: list[ExtractedItem] = []

    for index, item in enumerate(items):
        conflicts = conflicting_indexes.get(index)

        if conflicts:
            item = _add_note(
                item,
                (
                    "Conflicting ownership: the client and "
                    "development team are both assigned responsibility "
                    f"for {', '.join(sorted(conflicts))}. "
                    "Confirm who owns this responsibility."
                ),
            )

        updated.append(item)

    return updated


def _is_testing_only_evidence(item: ExtractedItem) -> bool:
    evidence = (
        f"{item.summary} {item.source_quote}"
    ).casefold()

    has_testing_evidence = bool(re.search(
        r"\b(?:test(?:ed|ing)?|qa|quality assurance|"
        r"acceptance criteria|sign[- ]?off)\b",
        evidence,
    ))

    has_feature_evidence = bool(re.search(
        r"\b(?:booking|payments?|checkout|login|"
        r"authentication|tracking|notifications?|"
        r"accounts?|search|upload|download|"
        r"messaging|registration|integration)\b",
        evidence,
    ))

    return has_testing_evidence and not has_feature_evidence


def _verify_answer_items(
    answer_text: str,
    question: str,
    answer_index: int,
    answer_id_index: int | None = None,
) -> list[ExtractedItem]:
    extracted_items = extract_requirements(answer_text)

    verified_items = verify_extracted_items(
        extracted_items,
        answer_text,
    )

    # Testing and QA describe completion criteria, not product features.
    if _question_dimension(question) == "definition_of_done":
        verified_items = [
            item.model_copy(update={"category": "constraint"})
            if _is_testing_only_evidence(item)
            else item
            for item in verified_items
        ]

    verified_items = enforce_vague_term_rules(verified_items)

    unique_index = (
        answer_id_index
        if answer_id_index is not None
        else answer_index
    )

    answer_items: list[ExtractedItem] = []

    for item_index, item in enumerate(verified_items, start=1):
        answer_items.append(
            item.model_copy(
                update={
                    "id": f"clarification-{unique_index}-{item_index}",
                    "source_type": "clarification_answer",
                    "source_question": question,
                    "linked_requirement_id": None,
                }
            )
        )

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
            r"pictures?|logos?|branding|assets?|graphics?|videos?|"
            r"product data|clinic information|doctor profiles?|"
            r"service descriptions?)\b",
            evidence,
        ))

        has_assignment = bool(re.search(
            r"\b(?:provide[sd]?|supply|supplie[sd]|create[sd]?|write|"
            r"written|source[sd]?|license[sd]?|licensed|stock|"
            r"royalty[- ]free|third[- ]party|purchase[sd]?|"
            r"responsible for|ownership|will handle|handles|"
            r"formatting|format)\b",
            evidence,
        ))

        return has_asset and has_assignment

    if expected_dimension == "definition_of_done":
        return bool(re.search(
            r"\b(?:acceptance criteria|sign[-.]off|approved by|"
            r"client approval|client approves|testing|tested|"
            r"deployment|completion criteria|complete when|"
            r"completed when|considered complete|must be met|"
            r"final version|all agreed features|"
            r"tested on desktop|tested on mobile|"
            r"tested across desktop and mobile)\b",
            evidence,
        ))

    if expected_dimension == "pages_or_scope":
        has_project = bool(re.search(
            r"\b(?:website|web site|web application|store|platform|"
            r"mobile app|application)\b",
            evidence,
        ))

        has_page_count = bool(re.search(
            r"\b(?:exactly\s+)?(?:\d+|one|two|three|four|five|six|"
            r"seven|eight|nine|ten)\s+pages?\b",
            evidence,
        ))

        has_page_names = bool(re.search(
            r"\b(?:home|about|services?|contact|faq|pricing|"
            r"products?|cart|checkout|blog|portfolio|doctors?|team)\b",
            evidence,
        ))

        return (has_project and has_page_count) or has_page_names

    if expected_dimension == "deadline":
        return bool(
            re.search(
                r"\b(?:20\d{2}-\d{2}-\d{2}|"
                r"\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|"
                r"sep|oct|nov|dec)[a-z]*\s+20\d{2}|"
                r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|"
                r"nov|dec)[a-z]*\s+\d{1,2},?\s+20\d{2})\b",
                evidence,
                re.I,
            )
            or re.search(
                r"\b(?:within|in)\s+\d+\s*"
                r"(?:days?|weeks?|months?)\b",
                evidence,
                re.I,
            )
        )

    if expected_dimension == "core_features":
        return (
            candidate.category == "feature"
            and not _is_testing_only_evidence(candidate)
        )

    return False


def _candidate_matches_original_requirement(
    candidate: ExtractedItem,
    original_item: ExtractedItem,
    expected_dimension: str,
    question_dimension: str | None,
) -> bool:
    if not _candidate_matches_dimension(
        candidate,
        expected_dimension,
        question_dimension,
    ):
        return False

    original_evidence = (
        f"{original_item.summary} {original_item.source_quote}"
    ).casefold()

    candidate_evidence = (
        f"{candidate.summary} {candidate.source_quote}"
    ).casefold()

    if expected_dimension == "design_constraints":
        asks_for_visual_direction = bool(re.search(
            r"\b(?:attractive|aesthetic|modern|minimalist|"
            r"elegant|clean|visual direction|look and feel)\b",
            original_evidence,
        ))

        provides_only_responsiveness = bool(re.search(
            r"\bresponsive\b",
            candidate_evidence,
        )) and not bool(re.search(
            r"\b(?:brand guidelines?|style guide|palette|typography|"
            r"fonts?|logo usage|visual style|aesthetic|"
            r"look and feel|minimalist|elegant|modern)\b",
            candidate_evidence,
        ))

        if asks_for_visual_direction and provides_only_responsiveness:
            return False

    if expected_dimension == "content_ownership":
        original_assets = _asset_types(original_evidence)
        candidate_assets = _asset_types(candidate_evidence)

        if original_assets and not original_assets.issubset(candidate_assets):
            return False

    if (
        expected_dimension == "core_features"
        and _is_testing_only_evidence(candidate)
    ):
        return False

    return True


def _append_answer_evidence(
    original_item: ExtractedItem,
    candidate: ExtractedItem,
) -> list[str]:
    evidence = list(original_item.answer_evidence)

    new_evidence = candidate.source_quote.strip() or candidate.summary.strip()

    if new_evidence and new_evidence not in evidence:
        evidence.append(new_evidence)

    return evidence


def _apply_clarification(
    original_item: ExtractedItem,
    candidate: ExtractedItem,
    operation: str,
) -> ExtractedItem:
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
    reconciled_originals: list[ExtractedItem] = []
    retained_answers: list[ExtractedItem] = []
    retained_ids: set[str] = set()

    dimension_counts: dict[str, int] = {}

    for item in original_items:
        dimension = _classify_item_dimension(item)
        dimension_counts[dimension] = dimension_counts.get(dimension, 0) + 1

    for answer_index, answer in enumerate(answers, start=1):
        operation = getattr(answer, "operation", None) or "RESOLVE"

        if operation == "ADD":
            for candidate in answers_by_index.get(answer_index, []):
                retained_answers.append(candidate)
                retained_ids.add(candidate.id)

    for original_item in original_items:
        resolved_item = original_item
        matched_any = False

        for answer_index, answer in enumerate(answers, start=1):
            operation = getattr(answer, "operation", None) or "RESOLVE"

            if operation not in ("RESOLVE", "UPDATE"):
                continue

            requested_id = getattr(answer, "requirement_id", None)

            if requested_id and requested_id != original_item.id:
                continue

            if operation == "RESOLVE" and (
                resolved_item.status != "Unclear"
                or resolved_item.resolved_by
            ):
                continue

            original_dimension = _classify_item_dimension(original_item)
            question_dimension = _question_dimension(answer.question)

            if (
                question_dimension is not None
                and question_dimension != original_dimension
            ):
                continue

            if requested_id:
                question_matches = requested_id == original_item.id
            else:
                question_matches = _question_addresses_item(
                    answer.question,
                    original_item,
                    allow_dimension_fallback=(
                        dimension_counts.get(original_dimension, 0) == 1
                    ),
                )

            if not question_matches:
                continue

            for candidate in answers_by_index.get(answer_index, []):
                if candidate.status != "Confirmed":
                    continue

                if not _candidate_matches_original_requirement(
                    candidate,
                    original_item,
                    original_dimension,
                    question_dimension,
                ):
                    continue

                checked = enforce_vague_term_rules([candidate])[0]

                if checked.status != "Confirmed":
                    continue

                resolved_item = _apply_clarification(
                    original_item=resolved_item,
                    candidate=checked,
                    operation=operation,
                )

                linked_candidate = checked.model_copy(
                    update={
                        "linked_requirement_id": original_item.id,
                    }
                )

                retained_answers.append(linked_candidate)
                retained_ids.add(linked_candidate.id)
                matched_any = True
                break

            if matched_any:
                break

        reconciled_originals.append(resolved_item)

    # Preserve relevant evidence for dimensions without an original item.
    # Unclear candidates must also be retained so unsupported answers
    # remain visible to the client.
    for answer_index, answer in enumerate(answers, start=1):
        operation = getattr(answer, "operation", None) or "RESOLVE"

        if operation == "ADD":
            continue

        question_dimension = _question_dimension(answer.question)

        if question_dimension is None:
            continue

        already_resolved = any(
            _classify_item_dimension(item) == question_dimension
            and item.resolved_by
            for item in reconciled_originals
        )

        if already_resolved:
            continue

        already_linked = any(
            item.source_type == "clarification_answer"
            and _classify_item_dimension(item) == question_dimension
            and item.linked_requirement_id
            for item in retained_answers
        )

        if already_linked:
            continue

        for candidate in answers_by_index.get(answer_index, []):
            if candidate.id in retained_ids:
                continue

            if not _candidate_matches_dimension(
                candidate,
                question_dimension,
                question_dimension,
            ):
                continue

            checked = enforce_vague_term_rules([candidate])[0]

            retained_answers.append(checked)
            retained_ids.add(checked.id)
            break

    return reconciled_originals, retained_answers


def reconcile_client_answers(
    payload: ReconcileRequest,
) -> ReconcileResponse:
    original_text = payload.original_text

    previous_answer_items: list[ExtractedItem] = []

    if payload.previous_analysis is not None:
        previous_analysis = payload.previous_analysis

        if (
            previous_analysis.original_text.strip()
            != original_text.strip()
        ):
            raise ValueError(
                "Previous analysis does not match the original request."
            )

        verified_original_items = [
            item.model_copy(deep=True)
            for item in previous_analysis.extracted_items
            if item.source_type == "original_request"
        ]

        previous_answer_items = [
            item.model_copy(deep=True)
            for item in previous_analysis.extracted_items
            if item.source_type == "clarification_answer"
        ]

        logger.info(
            "restored_previous_state original_items=%d previous_answers=%d",
            len(verified_original_items),
            len(previous_answer_items),
        )

    else:
        original_items = extract_requirements(original_text)

        verified_original_items = verify_extracted_items(
            original_items,
            original_text,
        )

        verified_original_items = enforce_vague_term_rules(
            verified_original_items
        )

    previous_id_numbers = []

    for item in previous_answer_items:
        match = re.match(r"^clarification-(\d+)-", item.id)

        if match:
            previous_id_numbers.append(int(match.group(1)))

    previous_max_id = max(previous_id_numbers, default=0)

    previous_answer_ids = {item.id for item in previous_answer_items}

    answers_by_index: dict[int, list[ExtractedItem]] = {}
    global_answer_indexes: dict[int, int] = {}

    for answer_index, answer in enumerate(payload.answers, start=1):
        global_index = previous_max_id + answer_index
        global_answer_indexes[answer_index] = global_index

        current_items = _verify_answer_items(
            answer_text=answer.answer,
            question=answer.question,
            answer_index=answer_index,
            answer_id_index=global_index,
        )

        answers_by_index[answer_index] = current_items

    all_items = (
        verified_original_items
        + previous_answer_items
        + [
            item
            for answer_items in answers_by_index.values()
            for item in answer_items
        ]
    )

    all_items = _flag_project_type_mismatch(
        all_items,
        original_text,
    )

    verified_original_items = [
        item for item in all_items
        if item.source_type == "original_request"
    ]

    previous_answer_items = [
        item for item in all_items
        if (
            item.source_type == "clarification_answer"
            and item.id in previous_answer_ids
        )
    ]

    current_answer_items = [
        item for item in all_items
        if (
            item.source_type == "clarification_answer"
            and item.id not in previous_answer_ids
        )
    ]

    answers_by_index = {
        answer_index: [
            item
            for item in current_answer_items
            if item.id.startswith(
                f"clarification-{global_answer_indexes[answer_index]}-"
            )
        ]
        for answer_index in range(1, len(payload.answers) + 1)
    }

    (
        reconciled_original_items,
        new_clarification_items,
    ) = _resolve_original_requirements(
        original_items=verified_original_items,
        answers=payload.answers,
        answers_by_index=answers_by_index,
    )

    active_items = (
        reconciled_original_items
        + previous_answer_items
        + new_clarification_items
    )

    active_items = _flag_ownership_conflicts(active_items)

    reconciled_original_items = [
        item for item in active_items
        if item.source_type == "original_request"
    ]

    all_clarification_items = [
        item for item in active_items
        if item.source_type == "clarification_answer"
    ]

    combined_items = (
        reconciled_original_items + all_clarification_items
    )

    revised_analysis = build_brief_response(
        original_text=original_text,
        verified_items=combined_items,
        used_fallback=False,
    )

    resolved_count = sum(
        1 for item in reconciled_original_items if item.resolved_by
    )

    linked_count = sum(
        1 for item in all_clarification_items
        if item.linked_requirement_id
    )

    added_count = sum(
        1 for item in all_clarification_items
        if not item.linked_requirement_id
    )

    logger.info(
        "reconciliation_completed answers=%d original_items=%d "
        "clarification_items=%d resolved_items=%d "
        "linked_answers=%d added_items=%d",
        len(payload.answers),
        len(reconciled_original_items),
        len(all_clarification_items),
        resolved_count,
        linked_count,
        added_count,
    )

    return ReconcileResponse(
        revised_analysis=revised_analysis,
        added_items=all_clarification_items,
        answered_questions=len(payload.answers),
    )
