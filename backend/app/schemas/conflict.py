
from pydantic import BaseModel


class ConflictEvidence(BaseModel):
    evidence_id: str
    document_id: int
    document_name: str
    content: str


# DAY 43 - Scope analysis
class ScopeAnalysis(BaseModel):
    assessment: str
    population_a: str | None = None
    population_b: str | None = None
    condition_a: str | None = None
    condition_b: str | None = None
    explanation: str


# DAY 43 - Transparent confidence assessment
class ConfidenceAssessment(BaseModel):
    level: str
    explanation: str
    basis: list[str]
    limitation: str


# DAY 44 - Conflict severity assessment
class SeverityAssessment(BaseModel):
    level: str
    explanation: str
    basis: list[str]
    limitation: str


# DAY 44 - Practical impact explanation
class PracticalImpact(BaseModel):
    explanation: str
    potential_consequences: list[str]
    evidence_ids: list[str]
    limitation: str


# DAY 44 - Evidence-grounded resolution recommendation
class ResolutionRecommendation(BaseModel):
    steps: list[str]
    evidence_ids: list[str]
    decision_status: str
    limitation: str


# DAY 45 - Explanation traceability
class ExplanationTrace(BaseModel):
    trace_id: str
    detection_method: str
    evidence_ids: list[str]
    comparison_basis: list[str]
    scope_consideration: str
    confidence_consideration: str
    verification_required: bool


class PotentialConflict(BaseModel):
    conflict_type: str
    status: str

    evidence_a: ConflictEvidence
    evidence_b: ConflictEvidence

    shared_terms: list[str]
    topic_overlap: float

    value_a: float | None = None
    value_b: float | None = None
    unit: str | None = None

    date_a: str | None = None
    date_b: str | None = None

    reason: str
    interpretation_a: str
    interpretation_b: str
    comparison: str
    confidence_limitation: str

    # DAY 43
    scope_analysis: ScopeAnalysis | None = None
    confidence_assessment: ConfidenceAssessment | None = None

    # DAY 44
    severity_assessment: SeverityAssessment | None = None
    practical_impact: PracticalImpact | None = None
    resolution_recommendation: ResolutionRecommendation | None = None

    # DAY 45
    explanation_trace: ExplanationTrace | None = None


class ConflictResponse(BaseModel):
    query: str
    workspace_id: int
    total_evidence_compared: int
    potential_conflict_count: int
    conflicts: list[PotentialConflict]


# --------------------------------------------------
# AGREEMENT DETECTION SCHEMAS
# --------------------------------------------------

class PotentialAgreement(BaseModel):
    agreement_type: str
    status: str

    evidence_a: ConflictEvidence
    evidence_b: ConflictEvidence

    shared_terms: list[str]
    topic_overlap: float

    value_a: float | None = None
    value_b: float | None = None
    unit: str | None = None

    date_a: str | None = None
    date_b: str | None = None

    reason: str
    confidence_limitation: str


class AgreementResponse(BaseModel):
    query: str
    workspace_id: int
    total_evidence_compared: int
    agreement_count: int
    agreements: list[PotentialAgreement]
