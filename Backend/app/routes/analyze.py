
import logging
import time
from collections import defaultdict, deque

from fastapi import APIRouter, HTTPException, Request

from app.samples import SAMPLES
from app.schemas.brief import (
    AnalyzeRequest,
    BriefAnalysisResponse,
    ReconcileRequest,
    ReconcileResponse,
)
from app.services.extraction import extract_requirements
from app.services.verification import verify_extracted_items
from app.services.brief_builder import build_brief_response
from app.services.reconciliation import reconcile_client_answers

logger = logging.getLogger("briefready.analyze")
router = APIRouter()

RATE_LIMIT_MAX = 20
RATE_LIMIT_WINDOW_SECONDS = 60

_request_log: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(client_ip: str) -> None:
    now = time.monotonic()
    timestamps = _request_log[client_ip]

    while timestamps and now - timestamps[0] > RATE_LIMIT_WINDOW_SECONDS:
        timestamps.popleft()

    if len(timestamps) >= RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please wait a moment and try again.",
        )

    timestamps.append(now)


@router.post("/api/analyze", response_model=BriefAnalysisResponse)
def analyze_request(
    payload: AnalyzeRequest,
    request: Request,
) -> BriefAnalysisResponse:

    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    start_time = time.perf_counter()
    text = payload.text.strip()

    if not text:
        raise HTTPException(
            status_code=400,
            detail="Request text cannot be empty.",
        )

    # Built-in samples use trusted, pre-verified extraction results.
    # Rebuild the response so the latest brief builder and question
    # generation logic are always applied.
    if payload.sample_id:
        sample = SAMPLES.get(payload.sample_id)

        if sample is None:
            raise HTTPException(
                status_code=400,
                detail="Invalid sample ID.",
            )

        sample = sample.model_copy(deep=True)

        if text != sample.original_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Sample text does not match the selected sample.",
            )

        try:
            response = build_brief_response(
                original_text=sample.original_text,
                verified_items=sample.extracted_items,
                used_fallback=False,
            )

        except Exception as exc:
            elapsed_ms = round(
                (time.perf_counter() - start_time) * 1000,
                2,
            )

            logger.error(
                "sample_analysis_failed sample_id=%s error_type=%s elapsed_ms=%s",
                payload.sample_id,
                type(exc).__name__,
                elapsed_ms,
            )

            raise HTTPException(
                status_code=500,
                detail="The built-in sample could not be processed.",
            ) from None

        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.info(
            "analyze_sample sample_id=%s chars=%d items=%d elapsed_ms=%s",
            payload.sample_id,
            len(text),
            len(response.extracted_items),
            elapsed_ms,
        )

        return response

    # Run the actual AI extraction and Python verification pipeline.
    try:
        extracted_items = extract_requirements(text)

        verified_items = verify_extracted_items(
            extracted_items,
            text,
        )

        response = build_brief_response(
            original_text=text,
            verified_items=verified_items,
            used_fallback=False,
        )

    except Exception as exc:
        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.error(
            "analyze_failed error_type=%s elapsed_ms=%s",
            type(exc).__name__,
            elapsed_ms,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "The analysis service could not process your request. "
                "Please try again shortly."
            ),
        ) from None

    elapsed_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2,
    )

    logger.info(
        "analyze_completed status=200 chars=%d "
        "items=%d missing_dimensions=%d elapsed_ms=%s fallback=%s",
        len(text),
        len(response.extracted_items),
        len(response.missing_dimensions),
        elapsed_ms,
        response.used_fallback,
    )

    return response


@router.post("/api/reconcile", response_model=ReconcileResponse)
def reconcile_request(
    payload: ReconcileRequest,
    request: Request,
) -> ReconcileResponse:

    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip)

    start_time = time.perf_counter()

    try:
        response = reconcile_client_answers(payload)

    except Exception as exc:
        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.error(
            "reconciliation_failed error_type=%s elapsed_ms=%s",
            type(exc).__name__,
            elapsed_ms,
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "The clarification service could not process your answers. "
                "Please try again shortly."
            ),
        ) from None

    elapsed_ms = round(
        (time.perf_counter() - start_time) * 1000,
        2,
    )

    logger.info(
        "reconciliation_completed status=200 answers=%d "
        "added_items=%d elapsed_ms=%s",
        response.answered_questions,
        len(response.added_items),
        elapsed_ms,
    )

    return response

