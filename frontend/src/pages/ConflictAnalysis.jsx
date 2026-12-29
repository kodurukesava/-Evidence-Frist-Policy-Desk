
import { useEffect, useState } from "react";
import api from "../services/api";
import "./ConflictAnalysis.css";

function ConflictAnalysis() {
    const [workspaces, setWorkspaces] = useState([]);
    const [workspaceId, setWorkspaceId] = useState("");
    const [query, setQuery] = useState(
        "What are the conflicting policies in the documents?"
    );

    const [result, setResult] = useState(null);
    const [loadingWorkspaces, setLoadingWorkspaces] = useState(true);
    const [searching, setSearching] = useState(false);
    const [error, setError] = useState("");

    const [selectedEvidence, setSelectedEvidence] = useState(null);
    const [loadingEvidence, setLoadingEvidence] = useState(false);
    const [evidenceError, setEvidenceError] = useState("");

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

    const handleWorkspaceChange = (value) => {
        setWorkspaceId(value);
        setResult(null);
        setSelectedEvidence(null);
        setError("");
        setEvidenceError("");
    };

    const analyzeConflicts = async (event) => {
        event.preventDefault();

        if (!workspaceId || !query.trim() || searching) {
            return;
        }

        setSearching(true);
        setError("");
        setResult(null);
        setSelectedEvidence(null);
        setEvidenceError("");

        try {
            const response = await api.get(
                `/evidence/conflicts/${workspaceId}`,
                {
                    params: {
                        query: query.trim(),
                    },
                }
            );

            setResult(response.data);
        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Unable to analyze potential conflicts."
            );
        } finally {
            setSearching(false);
        }
    };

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

    const closeEvidence = () => {
        setSelectedEvidence(null);
        setEvidenceError("");
    };

    const getConflictLabel = (type) => {
        const labels = {
            permission: "Permission conflict",
            obligation: "Obligation conflict",
            numeric: "Numerical conflict",
            date: "Date / deadline conflict",
        };

        return labels[type] || type || "Potential conflict";
    };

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

                    <h1>Evidence Conflict Analysis</h1>

                    <p>
                        Compare policy evidence passages and identify
                        potential inconsistencies across documents.
                    </p>
                </div>
            </header>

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

                <form onSubmit={analyzeConflicts}>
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
                                : "Analyze Potential Conflicts"}
                        </button>
                    </div>
                </form>
            </section>

            {error && (
                <div className="conflict-error" role="alert">
                    {error}
                </div>
            )}

            {searching && (
                <div className="conflict-loading">
                    Comparing retrieved evidence passages...
                </div>
            )}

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
                            <span>Potential conflicts</span>
                            <strong>
                                {result.potential_conflict_count}
                            </strong>
                        </div>

                        <div className="conflict-stat">
                            <span>Workspace ID</span>
                            <strong>{result.workspace_id}</strong>
                        </div>
                    </section>

                    {result.conflicts?.length === 0 ? (
                        <section className="conflict-empty">
                            <h2>No potential conflicts detected</h2>
                            <p>
                                The detector did not identify any potential
                                conflicts among the retrieved evidence.
                                This does not prove that all policies agree.
                            </p>
                        </section>
                    ) : (
                        <section className="conflict-results">
                            <h2>Potential conflict findings</h2>

                            <p className="conflict-result-description">
                                Review both original passages before
                                deciding whether the policies genuinely
                                contradict each other.
                            </p>

                            {result.conflicts.map((conflict, index) => (
                                <article
                                    className="conflict-card"
                                    key={`${conflict.evidence_a.evidence_id}-${conflict.evidence_b.evidence_id}-${index}`}
                                >
                                    <div className="conflict-card-header">
                                        <div>
                                            <span className="conflict-number">
                                                FINDING {index + 1}
                                            </span>

                                            <h3>
                                                {getConflictLabel(
                                                    conflict.conflict_type
                                                )}
                                            </h3>
                                        </div>

                                        <span className="conflict-status">
                                            Potential conflict
                                        </span>
                                    </div>

                                    <div className="conflict-metrics">
                                        <span>
                                            Topic overlap:{" "}
                                            {(
                                                conflict.topic_overlap * 100
                                            ).toFixed(0)}%
                                        </span>

                                        <span>
                                            Shared terms:{" "}
                                            {conflict.shared_terms?.join(", ") ||
                                                "Not available"}
                                        </span>
                                    </div>

                                    {(conflict.value_a != null ||
                                        conflict.value_b != null) && (
                                        <div className="conflict-values">
                                            <strong>Detected values:</strong>
                                            {" "}
                                            A: {conflict.value_a}{" "}
                                            {conflict.unit || ""}
                                            {" | "}
                                            B: {conflict.value_b}{" "}
                                            {conflict.unit || ""}
                                        </div>
                                    )}

                                    {(conflict.date_a || conflict.date_b) && (
                                        <div className="conflict-values">
                                            <strong>Detected dates:</strong>
                                            {" "}
                                            A: {conflict.date_a || "N/A"}
                                            {" | "}
                                            B: {conflict.date_b || "N/A"}
                                        </div>
                                    )}

                                    <div className="conflict-comparison">
                                        {[
                                            {
                                                label: "Evidence A",
                                                evidence: conflict.evidence_a,
                                            },
                                            {
                                                label: "Evidence B",
                                                evidence: conflict.evidence_b,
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
                                                        openEvidence(
                                                            evidence.evidence_id
                                                        )
                                                    }
                                                >
                                                    {evidence.evidence_id}
                                                </button>

                                                <h4>
                                                    {evidence.document_name}
                                                </h4>

                                                <p>{evidence.content}</p>

                                                <button
                                                    type="button"
                                                    className="conflict-view-button"
                                                    onClick={() =>
                                                        openEvidence(
                                                            evidence.evidence_id
                                                        )
                                                    }
                                                >
                                                    View original passage
                                                </button>
                                            </div>
                                        ))}
                                    </div>
                                </article>
                            ))}
                        </section>
                    )}
                </>
            )}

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
                            <strong>
                                {selectedEvidence.evidence_id}
                            </strong>

                            <h3>{selectedEvidence.document_name}</h3>

                            <div className="conflict-source-metadata">
                                <span>
                                    Version:{" "}
                                    {selectedEvidence.version_number}
                                </span>

                                <span>
                                    {selectedEvidence.is_current_version
                                        ? "Current version"
                                        : "Previous version"}
                                </span>

                                <span>
                                    Segment:{" "}
                                    {selectedEvidence.segment_index}
                                </span>

                                <span>
                                    Type:{" "}
                                    {selectedEvidence.segment_type}
                                </span>
                            </div>

                            {selectedEvidence.section_title && (
                                <p>
                                    Section:{" "}
                                    {selectedEvidence.section_title}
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

            <p className="conflict-disclaimer">
                Conflict detection uses rule-based screening. A potential
                conflict is not proof of a semantic contradiction.
                Always review the original source documents.
            </p>
        </div>
    );
}

export default ConflictAnalysis;
