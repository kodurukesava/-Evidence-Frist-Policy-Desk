
import pytest

from backend.app.services.conflict_detector import (
    detect_conflicts,
    detect_polarity,
    detect_agreements,
)


def make_evidence(evidence_id, content):
    return {
        "evidence_id": evidence_id,
        "document_id": evidence_id.split("-")[0],
        "document_name": f"{evidence_id}.txt",
        "content": content,
    }


# ============================================================
# CONFLICT DETECTION TESTS
# ============================================================

def test_detects_opposing_permission_statements():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "permission"


def test_detects_opposing_obligation_statements():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports within 30 days.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees must not submit expense reports within 30 days.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "obligation"


def test_does_not_flag_statements_with_same_polarity():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may work remotely on Mondays.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_does_not_flag_unrelated_topics():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not claim travel expenses.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_skips_evidence_with_identical_ids():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_ambiguous_polarity_is_not_classified():
    statement = (
        "Employees may work remotely but may not work remotely on Fridays."
    )

    category, polarity = detect_polarity(statement)

    assert category is None
    assert polarity is None


def test_empty_evidence_returns_zero_conflicts():
    result = detect_conflicts([])

    assert result["total_evidence_compared"] == 0
    assert result["potential_conflict_count"] == 0
    assert result["conflicts"] == []


# ============================================================
# NUMERIC CONFLICT TESTS
# ============================================================

def test_detects_conflicting_numeric_values_for_same_fact():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees receive 15 days of annual leave.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "numeric"
    assert result["conflicts"][0]["status"] == "potential_conflict"
    assert result["conflicts"][0]["evidence_a"]["evidence_id"] == "DOC-1-SEG-1"
    assert result["conflicts"][0]["evidence_b"]["evidence_id"] == "DOC-2-SEG-1"


def test_detects_conflicting_percentage_values_for_same_fact():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The annual performance bonus is 80 percent of the base amount.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "The annual performance bonus is 90 percent of the base amount.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "numeric"


def test_does_not_flag_different_numeric_facts():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees receive 15 days of technical training.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_does_not_flag_identical_numeric_values():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


# ============================================================
# DATE CONFLICT TESTS
# ============================================================

def test_detects_conflicting_dates_for_same_deadline():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "The final leave application deadline is 31 July 2026.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 1
    assert result["conflicts"][0]["conflict_type"] == "date"
    assert result["conflicts"][0]["status"] == "potential_conflict"


def test_does_not_flag_unrelated_dates():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "The annual training programme starts on 31 July 2026.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_does_not_flag_identical_dates_for_same_deadline():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


def test_skips_date_conflicts_for_identical_evidence_ids():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
        make_evidence(
            "DOC-1-SEG-1",
            "The final leave application deadline is 31 July 2026.",
        ),
    ]

    result = detect_conflicts(evidence)

    assert result["potential_conflict_count"] == 0


# ============================================================
# AGREEMENT DETECTION TESTS
# ============================================================

def test_detects_agreement_between_permission_statements():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees are permitted to work remotely on Fridays.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 1
    assert result["agreements"][0]["agreement_type"] == "permission"


def test_detects_agreement_between_obligation_statements():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports within 30 days.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees are required to submit expense reports within 30 days.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 1
    assert result["agreements"][0]["agreement_type"] == "obligation"


def test_detects_agreement_between_identical_numeric_facts():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 1
    assert result["agreements"][0]["agreement_type"] == "numeric"


def test_detects_agreement_between_identical_dates():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "The final leave application deadline is 30 June 2026.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 1
    assert result["agreements"][0]["agreement_type"] == "date"


def test_does_not_detect_agreement_for_opposing_permissions():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 0


def test_does_not_detect_agreement_for_different_numeric_values():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees receive 10 days of annual leave.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees receive 15 days of annual leave.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 0


def test_does_not_detect_agreement_for_unrelated_topics():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may claim travel expenses.",
        ),
    ]

    result = detect_agreements(evidence)

    assert result["agreement_count"] == 0


def test_empty_evidence_returns_no_agreements():
    result = detect_agreements([])

    assert result["agreement_count"] == 0
    assert result["agreements"] == []

# ============================================================
# DAY 43 - CONTEXT-AWARE SCOPE TESTS
# ============================================================

def test_scope_analysis_identifies_same_population():
    evidence = [
        make_evidence(
            "DOC-20-SEG-1",
            "Managers may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-21-SEG-1",
            "Managers may not work remotely on Fridays.",
        ),
    ]

    result = detect_conflicts(evidence)
    conflict = result["conflicts"][0]

    assert conflict["scope_analysis"]["assessment"] == "same_scope"


def test_scope_analysis_identifies_different_populations():
    evidence = [
        make_evidence(
            "DOC-22-SEG-1",
            "Managers may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-23-SEG-1",
            "Interns may not work remotely on Fridays.",
        ),
    ]

    result = detect_conflicts(evidence)
    conflict = result["conflicts"][0]

    assert conflict["scope_analysis"]["assessment"] == "different_population"


def test_scope_analysis_identifies_different_conditions():
    evidence = [
        make_evidence(
            "DOC-24-SEG-1",
            "Employees may work remotely on Fridays with manager approval.",
        ),
        make_evidence(
            "DOC-25-SEG-1",
            "Employees may not work remotely on Fridays without manager approval.",
        ),
    ]

    result = detect_conflicts(evidence)
    conflict = result["conflicts"][0]

    assert conflict["scope_analysis"]["assessment"] == "different_conditions"


def test_scope_analysis_marks_unclear_population_as_uncertain():
    evidence = [
        make_evidence(
            "DOC-26-SEG-1",
            "Remote work is permitted on Fridays.",
        ),
        make_evidence(
            "DOC-27-SEG-1",
            "Remote work is not permitted on Fridays.",
        ),
    ]

    result = detect_conflicts(evidence)
    conflict = result["conflicts"][0]

    assert conflict["scope_analysis"]["assessment"] == "scope_uncertain"
