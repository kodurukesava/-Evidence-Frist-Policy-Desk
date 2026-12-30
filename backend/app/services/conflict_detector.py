
import re
from datetime import datetime
from itertools import combinations


STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "to", "of", "in", "on", "for", "and", "or",
    "by", "with", "from", "that", "this", "these",
    "those", "it", "its", "be", "been", "being",
    "employee", "employees", "company", "policy",

    # Policy modality words are excluded from topic matching.
    "may", "can", "allowed", "permitted",
    "must", "shall", "required", "mandatory",
    "optional", "not",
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


AGREEMENT_OVERLAP_THRESHOLD = 0.8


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


def calculate_topic_overlap(
    first_terms: set[str],
    second_terms: set[str],
) -> dict | None:
    """Calculate topic overlap between two sets of terms."""

    if not first_terms or not second_terms:
        return None

    shared_terms = first_terms.intersection(second_terms)

    overlap = len(shared_terms) / min(
        len(first_terms),
        len(second_terms),
    )

    return {
        "shared_terms": sorted(shared_terms),
        "topic_overlap": round(overlap, 2),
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

    comparison = calculate_topic_overlap(
        first["context_terms"],
        second["context_terms"],
    )

    if comparison is None:
        return None

    if comparison["topic_overlap"] < 0.5:
        return None

    return comparison


def extract_date_facts(text: str) -> list[dict]:
    """Extract dates written as DD Month YYYY."""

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

    comparison = calculate_topic_overlap(
        first["context_terms"],
        second["context_terms"],
    )

    if comparison is None:
        return None

    if comparison["topic_overlap"] < 0.5:
        return None

    return comparison


def build_evidence_details(evidence: dict) -> dict:
    """Build a consistent evidence object."""

    return {
        "evidence_id": evidence["evidence_id"],
        "document_id": evidence["document_id"],
        "document_name": evidence["document_name"],
        "content": evidence["content"],
    }


def build_conflict_explanation(
    conflict_type: str,
    evidence_a: dict,
    evidence_b: dict,
    value_a=None,
    value_b=None,
    unit=None,
    date_a=None,
    date_b=None,
) -> dict:
    """Explain why two evidence passages may conflict."""

    content_a = evidence_a["content"]
    content_b = evidence_b["content"]

    if conflict_type in {"permission", "obligation"}:

        interpretation_a = (
            f"Passage A expresses a {conflict_type} statement: "
            f"{content_a}"
        )

        interpretation_b = (
            f"Passage B expresses an opposing {conflict_type} "
            f"statement: {content_b}"
        )

        comparison = (
            f"The passages express opposing {conflict_type} "
            "positions on an overlapping topic."
        )

        reason = (
            f"The detector identified opposing {conflict_type} "
            "polarity in passages with overlapping topic terms."
        )

    elif conflict_type == "numeric":

        interpretation_a = (
            f"Passage A specifies {value_a} {unit}."
        )

        interpretation_b = (
            f"Passage B specifies {value_b} {unit}."
        )

        comparison = (
            f"The numerical values differ: "
            f"{value_a} versus {value_b} {unit}."
        )

        reason = (
            "The passages contain different numerical values "
            "with matching units and overlapping topic terms."
        )

    elif conflict_type == "date":

        interpretation_a = (
            f"Passage A specifies the date {date_a}."
        )

        interpretation_b = (
            f"Passage B specifies the date {date_b}."
        )

        comparison = (
            f"The dates differ: {date_a} versus {date_b}."
        )

        reason = (
            "The passages contain different dates with "
            "overlapping topic terms."
        )

    else:

        interpretation_a = content_a
        interpretation_b = content_b
        comparison = "The passages may differ."
        reason = "A potential difference was detected."

    return {
        "reason": reason,
        "interpretation_a": interpretation_a,
        "interpretation_b": interpretation_b,
        "comparison": comparison,
        "confidence_limitation": (
            "This is a rule-based potential conflict, not proof "
            "of a semantic contradiction. The passages may have "
            "different scopes, conditions, contexts, or effective "
            "dates. Review the original documents before drawing "
            "a conclusion."
        ),
    }


def detect_conflicts(evidence_items: list[dict]) -> dict:
    """
    Identify potential contradictions between evidence passages.

    Supports opposing permission statements, opposing obligation
    statements, conflicting numerical values, and conflicting dates.

    This is rule-based screening, not proof of contradiction.
    """

    potential_conflicts = []

    for first, second in combinations(evidence_items, 2):

        if first["evidence_id"] == second["evidence_id"]:
            continue

        evidence_a = build_evidence_details(first)
        evidence_b = build_evidence_details(second)

        # 1. Permission and obligation conflicts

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

            comparison = calculate_topic_overlap(
                extract_topic_terms(first["content"]),
                extract_topic_terms(second["content"]),
            )

            if (
                comparison is not None
                and comparison["topic_overlap"] >= 0.5
            ):

                explanation = build_conflict_explanation(
                    conflict_type=first_category,
                    evidence_a=evidence_a,
                    evidence_b=evidence_b,
                )

                potential_conflicts.append({
                    "conflict_type": first_category,
                    "status": "potential_conflict",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    **explanation,
                })

        # 2. Numerical conflicts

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

                explanation = build_conflict_explanation(
                    conflict_type="numeric",
                    evidence_a=evidence_a,
                    evidence_b=evidence_b,
                    value_a=first_fact["value"],
                    value_b=second_fact["value"],
                    unit=first_fact["unit"],
                )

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
                    **explanation,
                })

        # 3. Date and deadline conflicts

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

                explanation = build_conflict_explanation(
                    conflict_type="date",
                    evidence_a=evidence_a,
                    evidence_b=evidence_b,
                    date_a=first_date["value"],
                    date_b=second_date["value"],
                )

                potential_conflicts.append({
                    "conflict_type": "date",
                    "status": "potential_conflict",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    "date_a": first_date["value"],
                    "date_b": second_date["value"],
                    **explanation,
                })

    return {
        "total_evidence_compared": len(evidence_items),
        "potential_conflict_count": len(potential_conflicts),
        "conflicts": potential_conflicts,
    }


def detect_agreements(evidence_items: list[dict]) -> dict:
    """
    Identify potential agreements between evidence passages.

    Supports matching permission statements, matching obligation
    statements, identical numerical facts, and identical dates.

    Agreement detection is conservative and rule-based.
    It does not prove identical meaning.
    """

    potential_agreements = []

    for first, second in combinations(evidence_items, 2):

        if first["evidence_id"] == second["evidence_id"]:
            continue

        evidence_a = build_evidence_details(first)
        evidence_b = build_evidence_details(second)

        policy_agreement_found = False

        # 1. Permission and obligation agreements

        first_category, first_polarity = detect_polarity(
            first["content"]
        )

        second_category, second_polarity = detect_polarity(
            second["content"]
        )

        if (
            first_category is not None
            and first_category == second_category
            and first_polarity == second_polarity
        ):

            comparison = calculate_topic_overlap(
                extract_topic_terms(first["content"]),
                extract_topic_terms(second["content"]),
            )

            if (
                comparison is not None
                and comparison["topic_overlap"]
                >= AGREEMENT_OVERLAP_THRESHOLD
            ):

                potential_agreements.append({
                    "agreement_type": first_category,
                    "status": "potential_agreement",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    "reason": (
                        f"Both passages express the same "
                        f"{first_category} polarity on a "
                        "strongly overlapping topic."
                    ),
                    "confidence_limitation": (
                        "This is a rule-based potential agreement, "
                        "not proof that both passages have identical "
                        "meaning or apply under the same conditions. "
                        "Review their original context."
                    ),
                })

                policy_agreement_found = True

        # Avoid counting a numerical or date detail separately
        # when it is already part of a matching policy statement.

        if policy_agreement_found:
            continue

        # 2. Identical numerical facts

        first_facts = extract_numeric_facts(first["content"])
        second_facts = extract_numeric_facts(second["content"])

        for first_fact in first_facts:
            for second_fact in second_facts:

                if first_fact["unit"] != second_fact["unit"]:
                    continue

                if first_fact["value"] != second_fact["value"]:
                    continue

                comparison = calculate_topic_overlap(
                    first_fact["context_terms"],
                    second_fact["context_terms"],
                )

                if (
                    comparison is None
                    or comparison["topic_overlap"]
                    < AGREEMENT_OVERLAP_THRESHOLD
                ):
                    continue

                potential_agreements.append({
                    "agreement_type": "numeric",
                    "status": "potential_agreement",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    "value_a": first_fact["value"],
                    "value_b": second_fact["value"],
                    "unit": first_fact["unit"],
                    "reason": (
                        "Both passages contain the same numerical "
                        "value and unit with strongly overlapping "
                        "topic terms."
                    ),
                    "confidence_limitation": (
                        "Matching numerical values do not prove "
                        "that the statements have identical meaning "
                        "or scope. Review the original passages."
                    ),
                })

        # 3. Identical dates

        first_dates = extract_date_facts(first["content"])
        second_dates = extract_date_facts(second["content"])

        for first_date in first_dates:
            for second_date in second_dates:

                if first_date["value"] != second_date["value"]:
                    continue

                comparison = calculate_topic_overlap(
                    first_date["context_terms"],
                    second_date["context_terms"],
                )

                if (
                    comparison is None
                    or comparison["topic_overlap"]
                    < AGREEMENT_OVERLAP_THRESHOLD
                ):
                    continue

                potential_agreements.append({
                    "agreement_type": "date",
                    "status": "potential_agreement",
                    "evidence_a": evidence_a,
                    "evidence_b": evidence_b,
                    "shared_terms": comparison["shared_terms"],
                    "topic_overlap": comparison["topic_overlap"],
                    "date_a": first_date["value"],
                    "date_b": second_date["value"],
                    "reason": (
                        "Both passages specify the same date "
                        "with strongly overlapping topic terms."
                    ),
                    "confidence_limitation": (
                        "Matching dates do not prove that both "
                        "statements refer to exactly the same event "
                        "or deadline. Review their original context."
                    ),
                })

    return {
        "agreement_count": len(potential_agreements),
        "agreements": potential_agreements,
    }
