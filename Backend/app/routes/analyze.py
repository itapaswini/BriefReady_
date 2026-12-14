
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

    try:
        if payload.sample_id:
            if payload.sample_id not in SAMPLES:
                raise HTTPException(
                    status_code=400,
                    detail="Unknown sample selected.",
                )

            sample = SAMPLES[payload.sample_id]
            original_text = sample.original_text
        else:
            original_text = payload.text

        extracted_items = extract_requirements(original_text)

        verified_items = verify_extracted_items(
            extracted_items,
            original_text,
        )

        response = build_brief_response(
            original_text=original_text,
            verified_items=verified_items,
            used_fallback=False,
        )

    except HTTPException:
        raise

    except Exception:
        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.exception(
            "analysis_failed elapsed_ms=%s",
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
        "analysis_completed status=200 items=%d elapsed_ms=%s",
        len(response.extracted_items),
        elapsed_ms,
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

    except HTTPException:
        raise

    except Exception:
        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.exception(
            "reconciliation_failed elapsed_ms=%s",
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
