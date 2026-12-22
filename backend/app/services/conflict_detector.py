
import re
from datetime import datetime
from itertools import combinations


STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "to", "of", "in", "on", "for", "and", "or",
    "by", "with", "from", "that", "this", "these",
    "those", "it", "its", "be", "been", "being",
    "employee", "employees", "company", "policy",
}


POLARITY_PATTERNS = {
    "permission": {
        "positive": [
            r"\bmay\b",
            r"\bcan\b",
            r"\ballowed\b",
            r"\bpermitted\b",
        ],
        "negative": [
            r"\bmay not\b",
            r"\bcannot\b",
            r"\bcan't\b",
            r"\bnot allowed\b",
            r"\bnot permitted\b",
            r"\bprohibited\b",
            r"\bforbidden\b",
        ],
    },
    "obligation": {
        "positive": [
            r"\bmust\b",
            r"\bshall\b",
            r"\brequired\b",
            r"\bmandatory\b",
        ],
        "negative": [
            r"\bmust not\b",
            r"\bshall not\b",
            r"\bnot required\b",
            r"\boptional\b",
        ],
    },
}


def normalize_text(text: str) -> str:
    """Normalize text for consistent comparison."""
    return re.sub(r"\s+", " ", text.casefold()).strip()


def extract_topic_terms(text: str) -> set[str]:
    """Extract meaningful words while excluding common terms."""
    words = re.findall(
        r"\b[a-z0-9]+\b",
        normalize_text(text),
    )

    return {
        word
        for word in words
        if word not in STOP_WORDS
    }


def detect_polarity(text: str):
    """Identify positive or negative policy expressions."""
    normalized = normalize_text(text)
    detected_categories = []

    for category, expressions in POLARITY_PATTERNS.items():
        negative_found = any(
            re.search(pattern, normalized)
            for pattern in expressions["negative"]
        )

        positive_text = normalized

        for pattern in expressions["negative"]:
            positive_text = re.sub(
                pattern,
                " ",
                positive_text,
            )

        positive_found = any(
            re.search(pattern, positive_text)
            for pattern in expressions["positive"]
        )

        if positive_found and negative_found:
            continue

        if positive_found:
            detected_categories.append((category, "positive"))

        elif negative_found:
            detected_categories.append((category, "negative"))

    if len(detected_categories) == 1:
        return detected_categories[0]

    return None, None


def extract_numeric_facts(text: str) -> list[dict]:
    """Extract numerical values with supported units."""

    normalized = normalize_text(text)

    pattern = re.compile(
        r"\b(?P<value>\d+(?:\.\d+)?)\s*"
        r"(?P<unit>days?(?![a-z])|percent\b|%)"
    )

    facts = []

    for match in pattern.finditer(normalized):
        unit = match.group("unit")

        if unit in {"percent", "%"}:
            unit = "percent"
        else:
            unit = "days"

        context_text = (
            normalized[:match.start()]
            + " "
            + normalized[match.end():]
        )

        facts.append({
            "value": float(match.group("value")),
            "unit": unit,
            "context_terms": extract_topic_terms(context_text),
        })

    return facts


def compare_numeric_facts(first: dict, second: dict):
    """Compare numerical facts with matching units and topics."""

    if first["unit"] != second["unit"]:
        return None

    if first["value"] == second["value"]:
        return None

    first_terms = first["context_terms"]
    second_terms = second["context_terms"]

    if not first_terms or not second_terms:
        return None

    shared_terms = first_terms.intersection(second_terms)

    topic_overlap = len(shared_terms) / min(
        len(first_terms),
        len(second_terms),
    )

    if topic_overlap < 0.5:
        return None

    return {
        "shared_terms": sorted(shared_terms),
        "topic_overlap": round(topic_overlap, 2),
    }


def extract_date_facts(text: str) -> list[dict]:
    """
    Extract dates written as DD Month YYYY.
    Invalid calendar dates are ignored.
    """

    normalized = normalize_text(text)

    pattern = re.compile(
        r"\b(?P<day>\d{1,2})\s+"
        r"(?P<month>january|february|march|april|may|june|"
        r"july|august|september|october|november|december)\s+"
        r"(?P<year>\d{4})\b"
    )

    facts = []

    for match in pattern.finditer(normalized):
        try:
            parsed_date = datetime.strptime(
                match.group(0),
                "%d %B %Y",
            ).date()
        except ValueError:
            continue

        context_text = (
            normalized[:match.start()]
            + " "
            + normalized[match.end():]
        )

        facts.append({
            "value": parsed_date.isoformat(),
            "context_terms": extract_topic_terms(context_text),
        })

    return facts


def compare_date_facts(first: dict, second: dict):
    """Compare dates when their surrounding topics match."""

    if first["value"] == second["value"]:
        return None

    first_terms = first["context_terms"]
    second_terms = second["context_terms"]

    if not first_terms or not second_terms:
        return None

    shared_terms = first_terms.intersection(second_terms)

    topic_overlap = len(shared_terms) / min(
        len(first_terms),
        len(second_terms),
    )

    if topic_overlap < 0.5:
        return None

    return {
        "shared_terms": sorted(shared_terms),
        "topic_overlap": round(topic_overlap, 2),
    }


def build_evidence_details(evidence: dict) -> dict:
    """Build a consistent evidence object."""

    return {
        "evidence_id": evidence["evidence_id"],
        "document_id": evidence["document_id"],
        "document_name": evidence["document_name"],
        "content": evidence["content"],
    }


def detect_conflicts(evidence_items: list[dict]) -> dict:
    """
    Identify potential contradictions between evidence passages.

    Supports:
    - Opposing permission statements.
    - Opposing obligation statements.
    - Conflicting numerical values.
    - Conflicting dates and deadlines.

    This is a rule-based screening method, not proof
    of semantic contradiction.
    """

    potential_conflicts = []

    for first, second in combinations(evidence_items, 2):

        # Skip comparisons against the same evidence ID.
        if first["evidence_id"] == second["evidence_id"]:
            continue

        evidence_a = build_evidence_details(first)
        evidence_b = build_evidence_details(second)

        # -------------------------------------------------
        # 1. Permission and obligation conflicts
        # -------------------------------------------------

        first_category, first_polarity = detect_polarity(
            first["content"]
        )

        second_category, second_polarity = detect_polarity(
            second["content"]
        )

        if (
            first_category is not None
            and first_category == second_category
            and first_polarity != second_polarity
        ):
            first_terms = extract_topic_terms(first["content"])
            second_terms = extract_topic_terms(second["content"])

            shared_terms = first_terms.intersection(second_terms)

            if first_terms and second_terms:
                topic_overlap = len(shared_terms) / min(
                    len(first_terms),
                    len(second_terms),
                )

                if topic_overlap >= 0.5:
                    potential_conflicts.append({
                        "conflict_type": first_category,
                        "status": "potential_conflict",
                        "evidence_a": evidence_a,
                        "evidence_b": evidence_b,
                        "shared_terms": sorted(shared_terms),
                        "topic_overlap": round(topic_overlap, 2),
                    })

        # -------------------------------------------------
        # 2. Numerical conflicts
        # -------------------------------------------------

        first_facts = extract_numeric_facts(first["content"])
        second_facts = extract_numeric_facts(second["content"])

        for first_fact in first_facts:
            for second_fact in second_facts:

                comparison = compare_numeric_facts(
                    first_fact,
                    second_fact,
                )

                if comparison is None:
                    continue

                potential_conflicts.append({
                    "conflict_type": "numeric",
                    "status": "potential_conflict",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    "value_a": first_fact["value"],
                    "value_b": second_fact["value"],
                    "unit": first_fact["unit"],
                })

        # -------------------------------------------------
        # 3. Date and deadline conflicts
        # -------------------------------------------------

        first_dates = extract_date_facts(first["content"])
        second_dates = extract_date_facts(second["content"])

        for first_date in first_dates:
            for second_date in second_dates:

                comparison = compare_date_facts(
                    first_date,
                    second_date,
                )

                if comparison is None:
                    continue

                potential_conflicts.append({
                    "conflict_type": "date",
                    "status": "potential_conflict",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    "date_a": first_date["value"],
                    "date_b": second_date["value"],
                })

    return {
        "total_evidence_compared": len(evidence_items),
        "potential_conflict_count": len(potential_conflicts),
        "conflicts": potential_conflicts,
    }
