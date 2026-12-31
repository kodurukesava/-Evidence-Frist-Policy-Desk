import { useEffect, useState } from "react";
import api from "../services/api";
import "./ConflictAnalysis.css";

function ConflictAnalysis() {
    const [workspaces, setWorkspaces] = useState([]);
    const [workspaceId, setWorkspaceId] = useState("");
    const [query, setQuery] = useState(
        "What are the conflicting policies in the documents?"
    );

    const [mode, setMode] = useState("conflicts");
    const [typeFilter, setTypeFilter] = useState("all");
    const [documentFilter, setDocumentFilter] = useState("all");

    const [result, setResult] = useState(null);
    const [loadingWorkspaces, setLoadingWorkspaces] = useState(true);
    const [searching, setSearching] = useState(false);
    const [error, setError] = useState("");

    const [selectedEvidence, setSelectedEvidence] = useState(null);
    const [loadingEvidence, setLoadingEvidence] = useState(false);
    const [evidenceError, setEvidenceError] = useState("");

    // Load available workspaces.
    useEffect(() => {
        const loadWorkspaces = async () => {
            try {
                const response = await api.get("/workspaces/");
                const available = response.data || [];

                setWorkspaces(available);

                if (available.length > 0) {
                    setWorkspaceId(String(available[0].id));
                }
            } catch (err) {
                setError(
                    err.response?.data?.detail ||
                    "Unable to load workspaces."
                );
            } finally {
                setLoadingWorkspaces(false);
            }
        };

        loadWorkspaces();
    }, []);

    // Clear the current analysis.
    const clearAnalysis = () => {
        setResult(null);
        setSelectedEvidence(null);
        setError("");
        setEvidenceError("");
        setTypeFilter("all");
        setDocumentFilter("all");
    };

    // Handle workspace selection.
    const handleWorkspaceChange = (value) => {
        setWorkspaceId(value);
        clearAnalysis();
    };

    // Handle analysis mode selection.
    const handleModeChange = (value) => {
        setMode(value);
        clearAnalysis();

        setQuery(
            value === "conflicts"
                ? "What are the conflicting policies in the documents?"
                : "Which policies contain matching or consistent rules?"
        );
    };

    // DAY 45: Analyze conflicts or agreements.
    const analyzeEvidence = async (event) => {
        event.preventDefault();

        if (!workspaceId || !query.trim() || searching) {
            return;
        }

        setSearching(true);
        setError("");
        setResult(null);
        setSelectedEvidence(null);
        setEvidenceError("");
        setTypeFilter("all");
        setDocumentFilter("all");

        const endpoint =
    mode === "conflicts"
        ? "/evidence/conflicts/" + workspaceId
        : "/evidence/agreements/" + workspaceId;

        try {
            const response = await api.get(endpoint, {
                params: {
                    query: query.trim(),
                },
            });

            setResult(response.data);
        } catch (err) {
            setError(
    err.response?.data?.detail ||
    "Unable to analyze potential " + mode + "."
);
        } finally {
            setSearching(false);
        }
    };

    // Open the original evidence passage.
    const openEvidence = async (evidenceId) => {
        const match = /^DOC-(\d+)-VER-(\d+)-SEG-(\d+)$/.exec(
            evidenceId
        );

        if (!match) {
            setSelectedEvidence(null);
            setEvidenceError("Invalid evidence citation ID.");
            return;
        }

        const [, documentId, versionId, segmentId] = match;

        setSelectedEvidence(null);
        setEvidenceError("");
        setLoadingEvidence(true);

        try {
            const response = await api.get(
                `/documents/${documentId}/versions/${versionId}/segments/${segmentId}`
            );

            const evidence = response.data;

            if (String(evidence.workspace_id) !== String(workspaceId)) {
                throw new Error(
                    "This evidence does not belong to the selected workspace."
                );
            }

            setSelectedEvidence(evidence);
        } catch (err) {
            setEvidenceError(
                err.response?.data?.detail ||
                err.message ||
                "Unable to load the original evidence passage."
            );
        } finally {
            setLoadingEvidence(false);
        }
    };

    // Close the original evidence viewer.
    const closeEvidence = () => {
        setSelectedEvidence(null);
        setEvidenceError("");
    };

    // Conflict labels.
    const getConflictLabel = (type) => {
        const labels = {
            permission: "Permission conflict",
            obligation: "Obligation conflict",
            numeric: "Numerical conflict",
            date: "Date / deadline conflict",
        };

        return labels[type] || type || "Potential conflict";
    };

    // Agreement labels.
    const getAgreementLabel = (type) => {
        const labels = {
            permission: "Permission agreement",
            obligation: "Obligation agreement",
            numeric: "Numerical agreement",
            date: "Date / deadline agreement",
        };

        return labels[type] || type || "Potential agreement";
    };

    // Scope assessment labels.
    const getScopeLabel = (assessment) => {
        const labels = {
            same_scope: "Same scope",
            different_population: "Different population",
            different_conditions: "Different conditions",
            scope_uncertain: "Scope uncertain",
        };

        return labels[assessment] || "Scope not established";
    };

    // Confidence styling.
    const getConfidenceClass = (level) => {
        const normalized = (level || "").toLowerCase();

        if (normalized === "high") return "confidence-high";
        if (normalized === "medium") return "confidence-medium";
        if (normalized === "low") return "confidence-low";

        return "confidence-unknown";
    };

    // DAY 44: Severity styling.
    const getSeverityClass = (level) => {
        const normalized = (level || "").toLowerCase();

        if (
            ["low", "medium", "high", "critical"].includes(normalized)
        ) {
            return `severity-${normalized}`;
        }

        return "severity-unknown";
    };

    // Format recommendation decision status.
    const formatDecisionStatus = (status) => {
        return (status || "review required").replace(/_/g, " ");
    };

    // DAY 45: Format detection method.
    const formatDetectionMethod = (method) => {
        return (method || "Not available")
            .replace(/_/g, " ")
            .replace(/\b\w/g, (character) => character.toUpperCase());
    };

    // Select findings based on the current analysis mode.
    const findings =
        mode === "conflicts"
            ? result?.conflicts || []
            : result?.agreements || [];

    const getFindingType = (finding) =>
        mode === "conflicts"
            ? finding.conflict_type
            : finding.agreement_type;

    // Get unique document names.
    const documentNames = [
        ...new Set(
            findings
                .flatMap((finding) => [
                    finding.evidence_a?.document_name,
                    finding.evidence_b?.document_name,
                ])
                .filter(Boolean)
        ),
    ].sort();

    // Apply type and document filters.
    const filteredFindings = findings.filter((finding) => {
        const matchesType =
            typeFilter === "all" ||
            getFindingType(finding) === typeFilter;

        const matchesDocument =
            documentFilter === "all" ||
            finding.evidence_a?.document_name === documentFilter ||
            finding.evidence_b?.document_name === documentFilter;

        return matchesType && matchesDocument;
    });

    const selectedWorkspace = workspaces.find(
        (workspace) => String(workspace.id) === workspaceId
    );

    return (
        <div className="conflict-page">
            <header className="conflict-header">
                <div>
                    <span className="conflict-eyebrow">
                        EVIDENCE-FIRST POLICY DESK
                    </span>

                    <h1>Evidence Comparison &amp; Analysis</h1>

                    <p>
                        Compare evidence passages to identify potential
                        policy conflicts and agreements across documents.
                    </p>
                </div>
            </header>

            {/* Workspace and analysis selection */}
            <section className="conflict-search-panel">
                <div className="conflict-workspace-row">
                    <label htmlFor="conflict-workspace">
                        Select workspace
                    </label>

                    <select
                        id="conflict-workspace"
                        value={workspaceId}
                        onChange={(event) =>
                            handleWorkspaceChange(event.target.value)
                        }
                        disabled={loadingWorkspaces || searching}
                    >
                        {loadingWorkspaces && (
                            <option value="">
                                Loading workspaces...
                            </option>
                        )}

                        {!loadingWorkspaces && workspaces.length === 0 && (
                            <option value="">
                                No workspaces available
                            </option>
                        )}

                        {workspaces.map((workspace) => (
                            <option
                                key={workspace.id}
                                value={String(workspace.id)}
                            >
                                {workspace.name}
                            </option>
                        ))}
                    </select>
                </div>

                <div className="conflict-mode-selector">
                    <span className="conflict-mode-label">
                        Select analysis type
                    </span>

                    <div className="conflict-mode-buttons">
                        <button
                            type="button"
                            className={
                                mode === "conflicts"
                                    ? "conflict-mode-button active"
                                    : "conflict-mode-button"
                            }
                            onClick={() => handleModeChange("conflicts")}
                            disabled={searching}
                        >
                            Potential Conflicts
                        </button>

                        <button
                            type="button"
                            className={
                                mode === "agreements"
                                    ? "conflict-mode-button active"
                                    : "conflict-mode-button"
                            }
                            onClick={() => handleModeChange("agreements")}
                            disabled={searching}
                        >
                            Potential Agreements
                        </button>
                    </div>
                </div>

                <form onSubmit={analyzeEvidence}>
                    <label htmlFor="conflict-query">
                        What would you like to compare?
                    </label>

                    <textarea
                        id="conflict-query"
                        value={query}
                        onChange={(event) => setQuery(event.target.value)}
                        rows={3}
                        maxLength={500}
                        placeholder="Enter a policy topic or question..."
                        disabled={!workspaceId || searching}
                    />

                    <div className="conflict-search-footer">
                        <span>
                            {selectedWorkspace
                                ? `Workspace: ${selectedWorkspace.name}`
                                : "Select a workspace to continue"}
                        </span>

                        <button
                            type="submit"
                            disabled={
                                !workspaceId ||
                                !query.trim() ||
                                searching
                            }
                        >
                            {searching
                                ? "Analyzing..."
                                : mode === "conflicts"
                                    ? "Analyze Potential Conflicts"
                                    : "Analyze Potential Agreements"}
                        </button>
                    </div>
                </form>
            </section>

            {/* Error message */}
            {error && (
                <div className="conflict-error" role="alert">
                    {error}
                </div>
            )}

            {/* Loading message */}
            {searching && (
                <div className="conflict-loading">
                    Comparing retrieved evidence passages...
                </div>
            )}

            {/* Analysis results */}
            {result && !searching && (
                <>
                    <section className="conflict-summary">
                        <div className="conflict-stat">
                            <span>Evidence compared</span>
                            <strong>
                                {result.total_evidence_compared}
                            </strong>
                        </div>

                        <div className="conflict-stat">
                            <span>
                                {mode === "conflicts"
                                    ? "Potential conflicts"
                                    : "Potential agreements"}
                            </span>

                            <strong>
                                {mode === "conflicts"
                                    ? result.potential_conflict_count
                                    : result.agreement_count}
                            </strong>
                        </div>

                        <div className="conflict-stat">
                            <span>Workspace ID</span>
                            <strong>{result.workspace_id}</strong>
                        </div>
                    </section>

                    {/* Finding filters */}
                    {findings.length > 0 && (
                        <section className="conflict-filter-panel">
                            <div>
                                <label htmlFor="finding-type-filter">
                                    Filter by type
                                </label>

                                <select
                                    id="finding-type-filter"
                                    value={typeFilter}
                                    onChange={(event) =>
                                        setTypeFilter(event.target.value)
                                    }
                                >
                                    <option value="all">All types</option>
                                    <option value="permission">Permission</option>
                                    <option value="obligation">Obligation</option>
                                    <option value="numeric">Numeric</option>
                                    <option value="date">Date / deadline</option>
                                </select>
                            </div>

                            <div>
                                <label htmlFor="finding-document-filter">
                                    Filter by document
                                </label>

                                <select
                                    id="finding-document-filter"
                                    value={documentFilter}
                                    onChange={(event) =>
                                        setDocumentFilter(event.target.value)
                                    }
                                >
                                    <option value="all">All documents</option>

                                    {documentNames.map((name) => (
                                        <option key={name} value={name}>
                                            {name}
                                        </option>
                                    ))}
                                </select>
                            </div>

                            <p>
                                Showing {filteredFindings.length} of{" "}
                                {findings.length} findings
                            </p>
                        </section>
                    )}

                    {/* Empty states */}
                    {findings.length === 0 ? (
                        <section className="conflict-empty">
                            <h2>
                                {mode === "conflicts"
                                    ? "No potential conflicts detected"
                                    : "No potential agreements detected"}
                            </h2>

                            <p>
                                {mode === "conflicts"
                                    ? "The detector did not identify potential conflicts among the retrieved evidence. This does not prove that all policies agree."
                                    : "The detector did not identify sufficiently similar evidence passages to classify as potential agreements. This does not prove that no agreements exist."}
                            </p>
                        </section>
                    ) : filteredFindings.length === 0 ? (
                        <section className="conflict-empty">
                            <h2>No findings match these filters</h2>

                            <p>
                                Change the type or document filter to see
                                other findings.
                            </p>

                            <button
                                type="button"
                                className="conflict-reset-filter"
                                onClick={() => {
                                    setTypeFilter("all");
                                    setDocumentFilter("all");
                                }}
                            >
                                Clear filters
                            </button>
                        </section>
                    ) : (
                        <section className="conflict-results">
                            <h2>
                                {mode === "conflicts"
                                    ? "Potential conflict findings"
                                    : "Potential agreement findings"}
                            </h2>

                            <p className="conflict-result-description">
                                {mode === "conflicts"
                                    ? "Review both original passages before deciding whether the policies genuinely contradict each other."
                                    : "These passages appear to express matching policy information. Review the original sources before treating them as an established agreement."}
                            </p>

                            {filteredFindings.map((finding, index) => {
                                const scope = finding.scope_analysis;
                                const confidence = finding.confidence_assessment;

                                // DAY 44: Assessments.
                                const severity = finding.severity_assessment;
                                const impact = finding.practical_impact;
                                const recommendation =
                                    finding.resolution_recommendation;

                                // DAY 45: Explanation trace.
                                const explanationTrace =
                                    finding.explanation_trace;

                                return (
                                    <article
                                        className="conflict-card"
                                        key={`${finding.evidence_a.evidence_id}-${finding.evidence_b.evidence_id}-${index}`}
                                    >
                                        <div className="conflict-card-header">
                                            <div>
                                                <span className="conflict-number">
                                                    FINDING {index + 1}
                                                </span>

                                                <h3>
                                                    {mode === "conflicts"
                                                        ? getConflictLabel(finding.conflict_type)
                                                        : getAgreementLabel(finding.agreement_type)}
                                                </h3>
                                            </div>

                                            <span
                                                className={
                                                    mode === "conflicts"
                                                        ? "conflict-status"
                                                        : "agreement-status"
                                                }
                                            >
                                                {mode === "conflicts"
                                                    ? "Potential conflict"
                                                    : "Potential agreement"}
                                            </span>
                                        </div>

                                        <div className="conflict-metrics">
                                            <span>
                                                Topic overlap:{" "}
                                                {(finding.topic_overlap * 100).toFixed(0)}%
                                            </span>

                                            <span>
                                                Shared terms:{" "}
                                                {finding.shared_terms?.join(", ") ||
                                                    "Not available"}
                                            </span>
                                        </div>

                                        {(finding.value_a != null ||
                                            finding.value_b != null) && (
                                            <div className="conflict-values">
                                                <strong>Detected values:</strong>{" "}
                                                A: {finding.value_a}{" "}
                                                {finding.unit || ""}
                                                {" | "}
                                                B: {finding.value_b}{" "}
                                                {finding.unit || ""}
                                            </div>
                                        )}

                                        {(finding.date_a || finding.date_b) && (
                                            <div className="conflict-values">
                                                <strong>Detected dates:</strong>{" "}
                                                A: {finding.date_a || "N/A"}
                                                {" | "}
                                                B: {finding.date_b || "N/A"}
                                            </div>
                                        )}

                                        <section
                                            className={
                                                mode === "conflicts"
                                                    ? "conflict-explanation"
                                                    : "agreement-explanation"
                                            }
                                        >
                                            <h4>
                                                {mode === "conflicts"
                                                    ? "Why this may be a conflict"
                                                    : "Why these passages may agree"}
                                            </h4>

                                            <p>{finding.reason}</p>

                                            {mode === "conflicts" && (
                                                <>
                                                    <div>
                                                        <strong>Interpretation of A</strong>
                                                        <p>{finding.interpretation_a}</p>
                                                    </div>

                                                    <div>
                                                        <strong>Interpretation of B</strong>
                                                        <p>{finding.interpretation_b}</p>
                                                    </div>

                                                    <div>
                                                        <strong>Comparison</strong>
                                                        <p>{finding.comparison}</p>
                                                    </div>

                                                    {/* DAY 43: Scope analysis */}
                                                    <div className="conflict-day43-panel">
                                                        <h4>Scope analysis</h4>

                                                        {scope ? (
                                                            <>
                                                                <span className="scope-assessment">
                                                                    {getScopeLabel(scope.assessment)}
                                                                </span>

                                                                <p>{scope.explanation}</p>

                                                                <div className="scope-details">
                                                                    <div>
                                                                        <strong>Population A</strong>
                                                                        <p>{scope.population_a || "Not identified"}</p>
                                                                    </div>

                                                                    <div>
                                                                        <strong>Population B</strong>
                                                                        <p>{scope.population_b || "Not identified"}</p>
                                                                    </div>

                                                                    <div>
                                                                        <strong>Condition A</strong>
                                                                        <p>{scope.condition_a || "Not identified"}</p>
                                                                    </div>

                                                                    <div>
                                                                        <strong>Condition B</strong>
                                                                        <p>{scope.condition_b || "Not identified"}</p>
                                                                    </div>
                                                                </div>
                                                            </>
                                                        ) : (
                                                            <p>
                                                                Scope analysis is not available for this finding.
                                                            </p>
                                                        )}
                                                    </div>

                                                    {/* DAY 43: Confidence assessment */}
                                                    <div className="conflict-day43-panel">
                                                        <h4>Confidence assessment</h4>

                                                        {confidence ? (
                                                            <>
                                                                <span
                                                                    className={`confidence-level ${getConfidenceClass(confidence.level)}`}
                                                                >
                                                                    {confidence.level || "Unknown"} confidence
                                                                </span>

                                                                <p>{confidence.explanation}</p>

                                                                <strong>Assessment basis</strong>

                                                                {confidence.basis?.length > 0 ? (
                                                                    <ul className="confidence-basis">
                                                                        {confidence.basis.map((item, basisIndex) => (
                                                                            <li key={basisIndex}>
                                                                                {item}
                                                                            </li>
                                                                        ))}
                                                                    </ul>
                                                                ) : (
                                                                    <p>Assessment basis not provided.</p>
                                                                )}

                                                                <div className="confidence-limitation">
                                                                    <strong>Important limitation</strong>
                                                                    <p>{confidence.limitation}</p>
                                                                </div>
                                                            </>
                                                        ) : (
                                                            <p>
                                                                Confidence assessment is not available for this finding.
                                                            </p>
                                                        )}
                                                    </div>

                                                    {/* DAY 44: Severity assessment */}
                                                    <div className="conflict-day44-panel">
                                                        <h4>Severity assessment</h4>

                                                        {severity ? (
                                                            <>
                                                                <span
                                                                    className={`severity-level ${getSeverityClass(severity.level)}`}
                                                                >
                                                                    {severity.level || "Unknown"} severity
                                                                </span>

                                                                <p>{severity.explanation}</p>

                                                                <strong>Assessment basis</strong>

                                                                {severity.basis?.length > 0 ? (
                                                                    <ul>
                                                                        {severity.basis.map((item, severityIndex) => (
                                                                            <li key={severityIndex}>
                                                                                {item}
                                                                            </li>
                                                                        ))}
                                                                    </ul>
                                                                ) : (
                                                                    <p>
                                                                        Assessment basis not provided.
                                                                    </p>
                                                                )}

                                                                <div className="day44-limitation">
                                                                    <strong>Limitation</strong>
                                                                    <p>{severity.limitation}</p>
                                                                </div>
                                                            </>
                                                        ) : (
                                                            <p>
                                                                Severity assessment is not available for this finding.
                                                            </p>
                                                        )}
                                                    </div>

                                                    {/* DAY 44: Practical impact */}
                                                    <div className="conflict-day44-panel">
                                                        <h4>Practical impact</h4>

                                                        {impact ? (
                                                            <>
                                                                <p>{impact.explanation}</p>

                                                                <strong>
                                                                    Potential consequences
                                                                </strong>

                                                                {impact.potential_consequences?.length > 0 ? (
                                                                    <ul>
                                                                        {impact.potential_consequences.map((item, impactIndex) => (
                                                                            <li key={impactIndex}>
                                                                                {item}
                                                                            </li>
                                                                        ))}
                                                                    </ul>
                                                                ) : (
                                                                    <p>
                                                                        No potential consequences were provided.
                                                                    </p>
                                                                )}

                                                                <strong>
                                                                    Supporting evidence IDs
                                                                </strong>

                                                                <p>
                                                                    {impact.evidence_ids?.join(", ") ||
                                                                        "Not provided"}
                                                                </p>

                                                                <div className="day44-limitation">
                                                                    <strong>Limitation</strong>
                                                                    <p>{impact.limitation}</p>
                                                                </div>
                                                            </>
                                                        ) : (
                                                            <p>
                                                                Practical impact assessment is not available for this finding.
                                                            </p>
                                                        )}
                                                    </div>

                                                    {/* DAY 44: Resolution recommendation */}
                                                    <div className="conflict-day44-panel">
                                                        <h4>Resolution recommendation</h4>

                                                        {recommendation ? (
                                                            <>
                                                                <span className="recommendation-status">
                                                                    {formatDecisionStatus(
                                                                        recommendation.decision_status
                                                                    )}
                                                                </span>

                                                                <p className="recommendation-notice">
                                                                    Suggested review workflow — not an approved policy decision.
                                                                </p>

                                                                {recommendation.steps?.length > 0 ? (
                                                                    <ol>
                                                                        {recommendation.steps.map((step, stepIndex) => (
                                                                            <li key={stepIndex}>
                                                                                {step}
                                                                            </li>
                                                                        ))}
                                                                    </ol>
                                                                ) : (
                                                                    <p>
                                                                        No recommendation steps were provided.
                                                                    </p>
                                                                )}

                                                                <strong>
                                                                    Supporting evidence IDs
                                                                </strong>

                                                                <p>
                                                                    {recommendation.evidence_ids?.join(", ") ||
                                                                        "Not provided"}
                                                                </p>

                                                                <div className="day44-limitation">
                                                                    <strong>Limitation</strong>
                                                                    <p>{recommendation.limitation}</p>
                                                                </div>
                                                            </>
                                                        ) : (
                                                            <p>
                                                                Resolution recommendation is not available for this finding.
                                                            </p>
                                                        )}
                                                    </div>

                                                    {/* DAY 45: Explanation traceability */}
                                                    <section className="conflict-day45-panel">
                                                        <div className="day45-trace-header">
                                                            <div>
                                                                <span className="day45-trace-eyebrow">
                                                                    DAY 45 {"\u00B7"} AUDIT TRACE
                                                                </span>

                                                                <h4>
                                                                    Explanation traceability
                                                                </h4>
                                                            </div>

                                                            <span className="day45-verification-status">
                                                                Verification required
                                                            </span>
                                                        </div>

                                                        {explanationTrace ? (
                                                            <>
                                                                <div className="day45-trace-metadata">
                                                                    <div>
                                                                        <strong>Trace ID</strong>
                                                                        <p>
                                                                            {explanationTrace.trace_id}
                                                                        </p>
                                                                    </div>

                                                                    <div>
                                                                        <strong>Detection method</strong>
                                                                        <p>
                                                                            {formatDetectionMethod(
                                                                                explanationTrace.detection_method
                                                                            )}
                                                                        </p>
                                                                    </div>
                                                                </div>

                                                                <div className="day45-trace-section">
                                                                    <strong>Source evidence</strong>

                                                                    {explanationTrace.evidence_ids?.length > 0 ? (
                                                                        <div className="day45-trace-evidence">
                                                                            {explanationTrace.evidence_ids.map(
                                                                                (evidenceId, evidenceIndex) => (
                                                                                    <span
                                                                                        className="day45-evidence-item"
                                                                                        key={evidenceId}
                                                                                    >
                                                                                        {evidenceIndex > 0 && (
                                                                                            <span className="day45-evidence-separator">
                                                                                                ,
                                                                                            </span>
                                                                                        )}

                                                                                        <button
                                                                                            type="button"
                                                                                            onClick={() =>
                                                                                                openEvidence(evidenceId)
                                                                                            }
                                                                                        >
                                                                                            {evidenceId}
                                                                                        </button>
                                                                                    </span>
                                                                                )
                                                                            )}
                                                                        </div>
                                                                    ) : (
                                                                        <p>
                                                                            Evidence IDs are not available.
                                                                        </p>
                                                                    )}
                                                                </div>

                                                                <div className="day45-trace-section">
                                                                    <strong>Comparison basis</strong>

                                                                    {explanationTrace.comparison_basis?.length > 0 ? (
                                                                        <ul>
                                                                            {explanationTrace.comparison_basis.map(
                                                                                (item, traceIndex) => (
                                                                                    <li key={traceIndex}>
                                                                                        {item}
                                                                                    </li>
                                                                                )
                                                                            )}
                                                                        </ul>
                                                                    ) : (
                                                                        <p>
                                                                            Comparison details are not available.
                                                                        </p>
                                                                    )}
                                                                </div>

                                                                <div className="day45-trace-considerations">
                                                                    <div>
                                                                        <strong>
                                                                            Scope consideration
                                                                        </strong>

                                                                        <p>
                                                                            {explanationTrace.scope_consideration ||
                                                                                "Scope consideration is unavailable."}
                                                                        </p>
                                                                    </div>

                                                                    <div>
                                                                        <strong>
                                                                            Confidence consideration
                                                                        </strong>

                                                                        <p>
                                                                            {explanationTrace.confidence_consideration ||
                                                                                "Confidence consideration is unavailable."}
                                                                        </p>
                                                                    </div>
                                                                </div>

                                                                <div className="day45-trace-notice">
                                                                    <strong>
                                                                        Human verification required
                                                                    </strong>

                                                                    <p>
                                                                        {explanationTrace.verification_required
                                                                            ? "This trace documents how the potential conflict was identified. Review the original evidence and obtain authorized human review before making a policy decision."
                                                                            : "Verification status was not marked as required. Review the original evidence before making any policy decision."}
                                                                    </p>
                                                                </div>
                                                            </>
                                                        ) : (
                                                            <p>
                                                                Explanation traceability information is not available for this finding.
                                                            </p>
                                                        )}
                                                    </section>
                                                </>
                                            )}

                                            <div className="conflict-confidence">
                                                <strong>Detection limitation</strong>
                                                <p>
                                                    {finding.confidence_limitation}
                                                </p>
                                            </div>
                                        </section>

                                        {/* Original evidence comparison */}
                                        <div className="conflict-comparison">
                                            {[
                                                {
                                                    label: "Evidence A",
                                                    evidence: finding.evidence_a,
                                                },
                                                {
                                                    label: "Evidence B",
                                                    evidence: finding.evidence_b,
                                                },
                                            ].map(({ label, evidence }) => (
                                                <div
                                                    className="conflict-evidence"
                                                    key={evidence.evidence_id}
                                                >
                                                    <span className="conflict-evidence-label">
                                                        {label}
                                                    </span>

                                                    <button
                                                        type="button"
                                                        className="conflict-evidence-id"
                                                        onClick={() =>
                                                            openEvidence(evidence.evidence_id)
                                                        }
                                                    >
                                                        {evidence.evidence_id}
                                                    </button>

                                                    <h4>{evidence.document_name}</h4>

                                                    <p>{evidence.content}</p>

                                                    <button
                                                        type="button"
                                                        className="conflict-view-button"
                                                        onClick={() =>
                                                            openEvidence(evidence.evidence_id)
                                                        }
                                                    >
                                                        View original passage
                                                    </button>
                                                </div>
                                            ))}
                                        </div>
                                    </article>
                                );
                            })}
                        </section>
                    )}
                </>
            )}

            {/* Original source evidence viewer */}
            {(loadingEvidence || evidenceError || selectedEvidence) && (
                <section className="conflict-source-viewer">
                    <div className="conflict-source-header">
                        <div>
                            <span>ORIGINAL SOURCE</span>
                            <h2>Evidence Detail</h2>
                        </div>

                        <button
                            type="button"
                            onClick={closeEvidence}
                            aria-label="Close evidence viewer"
                        >
                            Close
                        </button>
                    </div>

                    {loadingEvidence && (
                        <p>Loading original evidence passage...</p>
                    )}

                    {evidenceError && (
                        <div className="conflict-error" role="alert">
                            {evidenceError}
                        </div>
                    )}

                    {selectedEvidence && !loadingEvidence && (
                        <>
                            <strong>{selectedEvidence.evidence_id}</strong>

                            <h3>{selectedEvidence.document_name}</h3>

                            <div className="conflict-source-metadata">
                                <span>
                                    Version: {selectedEvidence.version_number}
                                </span>

                                <span>
                                    {selectedEvidence.is_current_version
                                        ? "Current version"
                                        : "Previous version"}
                                </span>

                                <span>
                                    Segment: {selectedEvidence.segment_index}
                                </span>

                                <span>
                                    Type: {selectedEvidence.segment_type}
                                </span>
                            </div>

                            {selectedEvidence.section_title && (
                                <p>
                                    Section: {selectedEvidence.section_title}
                                </p>
                            )}

                            <div className="conflict-original-passage">
                                <h4>Exact original source passage</h4>
                                <p>{selectedEvidence.content}</p>
                            </div>
                        </>
                    )}
                </section>
            )}

            {/* Analysis disclaimer */}
            <p className="conflict-disclaimer">
                {mode === "conflicts"
                    ? "Conflict detection uses rule-based screening. A potential conflict is not proof of a semantic contradiction."
                    : "Agreement detection uses conservative rule-based screening. A potential agreement is not proof that two passages have identical meaning."}
                {" "}
                Always review the original source documents.
            </p>
        </div>
    );
}

export default ConflictAnalysis;
