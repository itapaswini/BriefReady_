
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


CoreDimension = Literal[
    "pages_or_scope",
    "core_features",
    "content_ownership",
    "deadline",
    "definition_of_done",
]

Dimension = Literal[
    "pages_or_scope",
    "core_features",
    "content_ownership",
    "deadline",
    "definition_of_done",
    "design_constraints",
]


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    sample_id: Optional[
        Literal["dental_clinic", "ecommerce", "fitness_app"]
    ] = None

    @field_validator("text")
    @classmethod
    def validate_text(cls, value):
        if not value.strip():
            raise ValueError("Request text cannot be empty or whitespace.")
        return value


class ExtractedItem(BaseModel):
    id: str
    category: Literal[
        "deliverable",
        "feature",
        "constraint",
        "deadline",
        "responsibility",
    ]
    status: Literal["Confirmed", "Unclear"]
    summary: str
    source_quote: str
    start: Optional[int] = None
    end: Optional[int] = None
    clarification_note: Optional[str] = None

    source_type: Literal[
        "original_request",
        "clarification_answer",
    ] = "original_request"

    source_question: Optional[str] = None
    resolved_by: Optional[str] = None
    linked_requirement_id: Optional[str] = None
    answer_evidence: list[str] = Field(default_factory=list)

    # Deterministic verification metadata.
    vague_terms: list[str] = Field(default_factory=list)
    vagueness_flags: list[
        Literal[
            "unspecified_metric",
            "open_ended_constraint",
        ]
    ] = Field(default_factory=list)


class MissingDimension(BaseModel):
    dimension: CoreDimension
    reason: str


class DimensionEvaluation(BaseModel):
    dimension: CoreDimension
    mentioned: bool
    sufficiently_specified: bool
    reason: str
    evidence: list[str] = Field(default_factory=list)


class AuditItem(BaseModel):
    code: Literal[
        "UNSPECIFIED_DIMENSION",
        "MISSING_DIMENSION",
        "VAGUE_REQUIREMENT",
        "UNRESOLVED_CONFLICT",
        "UNANSWERED_QUESTION",
    ]
    dimension: Optional[CoreDimension] = None
    item_id: Optional[str] = None
    points: int = Field(..., ge=0)
    reason: str


class ScoreLedgerEntry(BaseModel):
    rule: str
    delta: int
    dimension: Optional[Dimension] = None
    item_id: Optional[str] = None
    reason: str


class ClientQuestion(BaseModel):
    priority: int = Field(..., ge=1, le=5)

    # Retained for compatibility with existing consumers.
    related_to: str

    # Sprint 2: explicit question classification.
    target_dimension: Optional[Dimension] = None
    atomic_topic: Optional[str] = None

    # Each question must address one specific decision.
    question: str


class BriefAnalysisResponse(BaseModel):
    original_text: str
    extracted_items: list[ExtractedItem]
    missing_dimensions: list[MissingDimension]
    draft_brief: dict[str, str]
    deliverables_checklist: list[str]
    client_questions: list[ClientQuestion]
    ambiguity_score: int = Field(..., ge=0, le=100)
    used_fallback: bool = False

    # Deterministic evaluation outputs.
    dimension_evaluations: list[DimensionEvaluation] = Field(
        default_factory=list
    )
    audit_items: list[AuditItem] = Field(default_factory=list)

    # The score is exactly initial_score + the sum of ledger deltas.
    initial_score: int = Field(default=0, ge=0, le=100)
    score_ledger: list[ScoreLedgerEntry] = Field(default_factory=list)


class ClarificationAnswer(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    answer: str = Field(..., min_length=1, max_length=2000)
    requirement_id: Optional[str] = None
    operation: Optional[Literal["RESOLVE", "UPDATE", "ADD"]] = None

    @field_validator("question", "answer")
    @classmethod
    def validate_not_blank(cls, value):
        if not value.strip():
            raise ValueError("This field cannot be empty.")
        return value.strip()


class ReconcileRequest(BaseModel):
    original_text: str = Field(..., min_length=1, max_length=8000)
    answers: list[ClarificationAnswer] = Field(
        ...,
        min_length=1,
        max_length=5,
    )

    @field_validator("original_text")
    @classmethod
    def validate_original_text(cls, value):
        if not value.strip():
            raise ValueError("Original request cannot be empty.")
        return value.strip()


class ReconcileResponse(BaseModel):
    revised_analysis: BriefAnalysisResponse
    added_items: list[ExtractedItem]
    answered_questions: int
