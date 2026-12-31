
import re
from datetime import datetime
from itertools import combinations


STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were",
    "to", "of", "in", "on", "for", "and", "or",
    "by", "with", "from", "that", "this", "these",
    "those", "it", "its", "be", "been", "being",
    "employee", "employees", "company", "policy",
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
    return re.sub(r"\s+", " ", text.casefold()).strip()


def extract_topic_terms(text: str) -> set[str]:
    words = re.findall(r"\b[a-z0-9]+\b", normalize_text(text))

    return {
        word for word in words
        if word not in STOP_WORDS
    }


def calculate_topic_overlap(
    first_terms: set[str],
    second_terms: set[str],
) -> dict | None:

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
                pattern, " ", positive_text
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
                match.group(0), "%d %B %Y"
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

        interpretation_a = f"Passage A specifies {value_a} {unit}."
        interpretation_b = f"Passage B specifies {value_b} {unit}."

        comparison = (
            f"The numerical values differ: "
            f"{value_a} versus {value_b} {unit}."
        )

        reason = (
            "The passages contain different numerical values "
            "with matching units and overlapping topic terms."
        )

    elif conflict_type == "date":

        interpretation_a = f"Passage A specifies the date {date_a}."
        interpretation_b = f"Passage B specifies the date {date_b}."

        comparison = f"The dates differ: {date_a} versus {date_b}."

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


# ============================================================
# DAY 43 - CONTEXT-AWARE SCOPE ANALYSIS
# ============================================================

def analyze_evidence_scope(content_a: str, content_b: str) -> dict:
    """
    Conservatively compare explicit population and condition
    information in two evidence passages.
    """

    population_patterns = {
        "employees": r"\bemployees?\b",
        "managers": r"\bmanagers?\b",
        "interns": r"\binterns?\b",
        "contractors": r"\bcontractors?\b",
        "executives": r"\bexecutives?\b",
        "students": r"\bstudents?\b",
        "applicants": r"\bapplicants?\b",
        "customers": r"\bcustomers?\b",
    }

    condition_pattern = (
        r"\bwith\b[^,.]*"
        r"|\bwithout\b[^,.]*"
        r"|\bsubject to\b[^,.]*"
        r"|\bunless\b[^,.]*"
        r"|\bonly if\b[^,.]*"
        r"|\bprovided that\b[^,.]*"
    )

    def extract_population(text: str):
        normalized = normalize_text(text)

        matches = [
            population
            for population, pattern in population_patterns.items()
            if re.search(pattern, normalized)
        ]

        return matches[0] if len(matches) == 1 else None

    def extract_condition(text: str):
        normalized = normalize_text(text)

        matches = re.findall(condition_pattern, normalized)

        if not matches:
            return None

        return " | ".join(
            " ".join(match.split())
            for match in matches
        )

    population_a = extract_population(content_a)
    population_b = extract_population(content_b)

    condition_a = extract_condition(content_a)
    condition_b = extract_condition(content_b)

    if (
        population_a is not None
        and population_b is not None
        and population_a != population_b
    ):
        assessment = "different_population"
        explanation = (
            "The passages explicitly refer to different populations. "
            "The apparent conflict may be caused by different policy scope."
        )

    elif condition_a != condition_b and (
        condition_a is not None or condition_b is not None
    ):
        assessment = "different_conditions"
        explanation = (
            "The passages contain different or one-sided conditions. "
            "Their applicability may depend on those conditions."
        )

    elif (
        population_a is not None
        and population_a == population_b
        and condition_a == condition_b
    ):
        assessment = "same_scope"
        explanation = (
            "The passages identify the same population and no difference "
            "in the detected conditions was found."
        )

    else:
        assessment = "scope_uncertain"
        explanation = (
            "The passages do not provide enough explicit population "
            "and condition information to establish their scope."
        )

    return {
        "assessment": assessment,
        "population_a": population_a,
        "population_b": population_b,
        "condition_a": condition_a,
        "condition_b": condition_b,
        "explanation": explanation,
    }


# ============================================================
# DAY 43 - TRANSPARENT CONFLICT CONFIDENCE ASSESSMENT
# ============================================================

def assess_conflict_confidence(
    topic_overlap: float,
    scope_analysis: dict,
) -> dict:
    """
    Assign a transparent heuristic confidence level.

    These levels describe the strength of detected signals.
    They are not statistical probabilities or proof of conflict.
    """

    scope = scope_analysis["assessment"]

    basis = [
        f"Topic overlap: {topic_overlap:.2f}",
        f"Scope assessment: {scope}",
    ]

    if scope == "different_population":
        level = "low"
        explanation = (
            "The passages refer to different populations. "
            "Their apparent disagreement may be explained by "
            "different policy applicability."
        )

    elif topic_overlap >= 0.75 and scope == "same_scope":
        level = "high"
        explanation = (
            "The passages have strong topic overlap and the "
            "detected population and conditions indicate the "
            "same scope. This is a strong potential conflict signal."
        )

    elif topic_overlap >= 0.50:
        level = "medium"
        explanation = (
            "The passages have sufficient topic overlap to "
            "indicate a potential conflict, but their scope "
            "or conditions require further review."
        )

    else:
        level = "low"
        explanation = (
            "The topic overlap is limited, so the apparent "
            "conflict signal requires careful verification."
        )

    return {
        "level": level,
        "explanation": explanation,
        "basis": basis,
        "limitation": (
            "This level is a rule-based heuristic, not a "
            "statistical probability or proof of contradiction. "
            "It does not establish legal applicability or account "
            "for every contextual or effective-date difference. "
            "Review the original documents before drawing conclusions."
        ),
    }
# ============================================================
# DAY 45 - EXPLANATION TRACEABILITY
# ============================================================

def build_explanation_trace(conflict: dict) -> dict:
    """
    Build a deterministic audit trace from the detected conflict.

    The trace records the source evidence, detection method,
    comparison basis, scope and confidence limitations.

    It does not establish policy authority or make a final
    policy decision.
    """

    evidence_a = conflict.get("evidence_a", {})
    evidence_b = conflict.get("evidence_b", {})

    evidence_id_a = evidence_a.get("evidence_id")
    evidence_id_b = evidence_b.get("evidence_id")

    if not evidence_id_a or not evidence_id_b:
        raise ValueError(
            "Explanation trace requires two valid evidence IDs."
        )

    conflict_type = conflict.get("conflict_type")

    detection_methods = {
        "permission": "opposing_permission_polarity",
        "obligation": "opposing_obligation_polarity",
        "numeric": "different_numeric_values",
        "date": "different_dates",
    }

    detection_method = detection_methods.get(conflict_type)

    if detection_method is None:
        raise ValueError(
            "Unsupported conflict type for explanation trace."
        )

    comparison_basis = [
        f"Conflict type: {conflict_type}",
        f"Shared topic terms: {', '.join(conflict.get('shared_terms', []))}",
        f"Topic overlap: {conflict.get('topic_overlap', 0)}",
        conflict.get("comparison", ""),
    ]

    if conflict_type == "numeric":
        comparison_basis.append(
            f"Compared values: {conflict.get('value_a')} "
            f"and {conflict.get('value_b')} "
            f"{conflict.get('unit') or ''}".strip()
        )

    elif conflict_type == "date":
        comparison_basis.append(
            f"Compared dates: {conflict.get('date_a')} "
            f"and {conflict.get('date_b')}"
        )

    scope_analysis = conflict.get("scope_analysis") or {}
    confidence_assessment = conflict.get(
        "confidence_assessment"
    ) or {}

    scope_consideration = (
        scope_analysis.get("explanation")
        or "Scope analysis is unavailable; scope equivalence "
           "has not been established."
    )

    confidence_consideration = (
        confidence_assessment.get("explanation")
        or "Confidence assessment is unavailable."
    )

    return {
        "trace_id": (
            f"TRACE-{evidence_id_a}-{evidence_id_b}-{conflict_type}"
        ),
        "detection_method": detection_method,
        "evidence_ids": [
            evidence_id_a,
            evidence_id_b,
        ],
        "comparison_basis": comparison_basis,
        "scope_consideration": scope_consideration,
        "confidence_consideration": confidence_consideration,
        "verification_required": True,
    }

def detect_conflicts(evidence_items: list[dict]) -> dict:
    """
    Identify potential contradictions between evidence passages.

    Includes context-aware scope analysis and transparent
    heuristic confidence assessment. Scope differences do not
    automatically suppress a potential conflict.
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
                    first_fact, second_fact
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
                    first_date, second_date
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
    # 4. Attach scope and confidence assessments.

    for conflict in potential_conflicts:

        evidence_a = conflict["evidence_a"]
        evidence_b = conflict["evidence_b"]

        content_a = evidence_a["content"]
        content_b = evidence_b["content"]

        conflict["scope_analysis"] = analyze_evidence_scope(
            content_a,
            content_b,
        )

        conflict["confidence_assessment"] = assess_conflict_confidence(
            topic_overlap=conflict["topic_overlap"],
            scope_analysis=conflict["scope_analysis"],
        )

        # 5. Assess potential operational severity.

        conflict["severity_assessment"] = assess_conflict_severity(
            conflict_type=conflict["conflict_type"],
            scope_analysis=conflict["scope_analysis"],
            content_a=content_a,
            content_b=content_b,
        )

        # 6. Explain possible practical consequences.

        conflict["practical_impact"] = build_practical_impact(
            conflict_type=conflict["conflict_type"],
            evidence_a=evidence_a,
            evidence_b=evidence_b,
        )

        # 7. Provide evidence-grounded review recommendations.

        conflict["resolution_recommendation"] = (
            build_resolution_recommendation(
                evidence_a=evidence_a,
                evidence_b=evidence_b,
                conflict_type=conflict["conflict_type"],
                scope_analysis=conflict["scope_analysis"],
            )
        )
        # 8. DAY 45 - Attach explanation traceability.

        conflict["explanation_trace"] = (
            build_explanation_trace(conflict)
        )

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


# ============================================================
# DAY 44 - CONFLICT SEVERITY ASSESSMENT
# ============================================================

def assess_conflict_severity(
    conflict_type: str,
    scope_analysis: dict,
    content_a: str,
    content_b: str,
) -> dict:
    """
    Estimate the potential operational impact of a conflict.

    Severity is not the same as confidence and is not a
    determination of legal or policy significance.
    """

    combined_text = normalize_text(content_a + " " + content_b)
    scope = scope_analysis["assessment"]

    high_impact_patterns = [
        r"\bsafety\b",
        r"\bsecurity\b",
        r"\blegal\b",
        r"\bregulatory\b",
        r"\bcompliance\b",
        r"\bpayroll\b",
        r"\bpayment\b",
        r"\bfinancial\b",
        r"\bdata breach\b",
        r"\bpersonal data\b",
    ]

    high_impact_terms = [
        term for term in high_impact_patterns
        if re.search(term, combined_text)
    ]

    basis = [
        f"Conflict type: {conflict_type}",
        f"Scope assessment: {scope}",
    ]

    if high_impact_terms:
        basis.append(
            "Potential high-impact indicators: "
            + ", ".join(high_impact_terms)
        )

    if scope == "different_population":
        level = "low"
        explanation = (
            "The passages refer to different populations. "
            "The apparent disagreement may not affect the same "
            "people or policy scope."
        )

    elif high_impact_terms and scope == "same_scope":
        level = "critical"
        explanation = (
            "The passages share an identified scope and contain "
            "terms associated with potentially serious safety, "
            "security, legal, regulatory, compliance, or financial "
            "consequences. Immediate authorized review is advisable."
        )

    elif conflict_type in {"obligation", "numeric", "date"}:
        level = "high"
        explanation = (
            "The disagreement concerns an obligation, numerical "
            "threshold, or date. Applying inconsistent instructions "
            "could materially affect policy administration."
        )

    elif scope == "different_conditions":
        level = "medium"
        explanation = (
            "The passages contain different conditions. "
            "Clarifying when each condition applies may resolve "
            "the apparent disagreement."
        )

    else:
        level = "medium"
        explanation = (
            "The passages express opposing positions. "
            "Inconsistent interpretation could lead to different "
            "operational decisions."
        )

    return {
        "level": level,
        "explanation": explanation,
        "basis": basis,
        "limitation": (
            "Severity is a rule-based screening assessment, "
            "not a measured risk score or legal determination. "
            "The detector cannot establish actual harm, likelihood, "
            "or organizational impact from these passages alone."
        ),
    }


# ============================================================
# DAY 44 - PRACTICAL IMPACT EXPLANATION
# ============================================================

def build_practical_impact(
    conflict_type: str,
    evidence_a: dict,
    evidence_b: dict,
) -> dict:
    """
    Describe possible practical consequences without asserting
    that those consequences have actually occurred.
    """

    impact_by_type = {
        "permission": (
            "People may receive inconsistent instructions about "
            "whether an activity is permitted."
        ),
        "obligation": (
            "People or administrators may receive conflicting "
            "instructions about what action is required."
        ),
        "numeric": (
            "Different numerical thresholds or entitlements may "
            "lead to inconsistent calculations or decisions."
        ),
        "date": (
            "Different dates may cause inconsistent deadline "
            "interpretations or scheduling decisions."
        ),
    }

    explanation = impact_by_type.get(
        conflict_type,
        "The passages may lead to inconsistent policy interpretation."
    )

    return {
        "explanation": explanation,
        "potential_consequences": [
            "Inconsistent interpretation by different users or teams.",
            "Different decisions based on which passage is consulted.",
            "Additional review or clarification may be required.",
        ],
        "evidence_ids": [
            evidence_a["evidence_id"],
            evidence_b["evidence_id"],
        ],
        "limitation": (
            "These are possible consequences inferred from the "
            "detected difference. They are not confirmed incidents "
            "or measured organizational impacts."
        ),
    }


# ============================================================
# DAY 44 - EVIDENCE-GROUNDED RESOLUTION RECOMMENDATION
# ============================================================

def build_resolution_recommendation(
    evidence_a: dict,
    evidence_b: dict,
    conflict_type: str,
    scope_analysis: dict,
) -> dict:
    """
    Suggest a review process grounded in the two detected
    evidence passages. Never choose a winning policy automatically.
    """

    evidence_id_a = evidence_a["evidence_id"]
    evidence_id_b = evidence_b["evidence_id"]

    steps = [
        (
            f"Review both original passages: {evidence_id_a} "
            f"and {evidence_id_b}."
        ),
        (
            "Verify each document's approval status, issuing "
            "authority, and ownership with the responsible "
            "policy administrator."
        ),
        (
            "Check formally verified policy applicability and "
            "effective dates in authoritative policy metadata. "
            "Do not use upload or version-creation timestamps "
            "as substitutes."
        ),
    ]

    if scope_analysis["assessment"] != "same_scope":
        steps.append(
            "Ask the responsible policy owner to clarify whether "
            "the passages apply to different populations or conditions."
        )

    if conflict_type == "date":
        steps.append(
            "Confirm what event or deadline each date refers to "
            "before deciding whether the dates are contradictory."
        )

    elif conflict_type == "numeric":
        steps.append(
            "Verify the intended threshold, unit, calculation basis, "
            "and applicability with the authorized policy owner."
        )

    else:
        steps.append(
            "Obtain an explicit clarification of the conflicting "
            "permission or obligation from the authorized policy owner."
        )

    steps.extend([
        (
            "Record the authorized review outcome and its supporting "
            "evidence before changing policy guidance."
        ),
        (
            "Update or supersede conflicting policy text only after "
            "formal approval by the responsible authority."
        ),
    ])

    return {
        "steps": steps,
        "evidence_ids": [
            evidence_id_a,
            evidence_id_b,
        ],
        "decision_status": "requires_authorized_review",
        "limitation": (
            "This is a suggested review workflow, not an approved "
            "resolution. It does not determine which document takes "
            "precedence or authorize a policy change."
        ),
    }
