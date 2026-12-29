import { useEffect, useRef, useState } from "react";
import api from "../services/api";
import "./Chat.css";

function Chat() {
    const [workspaces, setWorkspaces] = useState([]);
    const [workspaceId, setWorkspaceId] = useState("");
    const [question, setQuestion] = useState("");
    const [messages, setMessages] = useState([]);
    const [loadingWorkspaces, setLoadingWorkspaces] = useState(true);
    const [sending, setSending] = useState(false);
    const [error, setError] = useState("");

    const messagesEndRef = useRef(null);
    const inputRef = useRef(null);

    // Load accessible workspaces.
    useEffect(() => {
        const loadWorkspaces = async () => {
            try {
                setLoadingWorkspaces(true);
                const response = await api.get("/workspaces/");

                const availableWorkspaces = response.data || [];
                setWorkspaces(availableWorkspaces);

                if (availableWorkspaces.length > 0) {
                    setWorkspaceId(String(availableWorkspaces[0].id));
                }
            } catch (err) {
                setError(
                    err.response?.data?.detail ||
                    "Unable to load workspaces. Please check the backend."
                );
            } finally {
                setLoadingWorkspaces(false);
            }
        };

        loadWorkspaces();
    }, []);

    // Automatically scroll to the latest message.
    useEffect(() => {
        messagesEndRef.current?.scrollIntoView({
            behavior: "smooth",
            block: "end",
        });
    }, [messages, sending]);

    // Clear previous conversation when workspace changes.
    const handleWorkspaceChange = (value) => {
        setWorkspaceId(value);
        setMessages([]);
        setError("");
    };

    // Ask the existing evidence-grounded backend API.
    const sendMessage = async (event) => {
        event?.preventDefault();

        const trimmedQuestion = question.trim();

        if (!trimmedQuestion || sending) {
            return;
        }

        if (!workspaceId) {
            setError("Please select a workspace first.");
            return;
        }

        const userMessage = {
            id: Date.now(),
            role: "user",
            content: trimmedQuestion,
        };

        setMessages((previous) => [...previous, userMessage]);
        setQuestion("");
        setError("");
        setSending(true);

        try {
            const response = await api.get(
                `/evidence/${workspaceId}`,
                {
                    params: {
                        query: trimmedQuestion,
                    },
                }
            );

            const result = response.data;

            const assistantMessage = {
                id: Date.now() + 1,
                role: "assistant",
                content: result.answer,
                status: result.status,
                evidence: result.evidence || [],
                citations: result.citations || [],
                citationsValid: result.citations_valid,
                uniqueEvidenceCount: result.unique_evidence_count ?? 0,
                duplicateEvidenceCount: result.duplicate_evidence_count ?? 0,
            };

            setMessages((previous) => [
                ...previous,
                assistantMessage,
            ]);
        } catch (err) {
            const detail =
                err.response?.data?.detail ||
                "Unable to generate an answer. Please try again.";

            setMessages((previous) => [
                ...previous,
                {
                    id: Date.now() + 1,
                    role: "error",
                    content: detail,
                },
            ]);
        } finally {
            setSending(false);
            inputRef.current?.focus();
        }
    };

    const clearConversation = () => {
        if (sending) return;

        setMessages([]);
        setQuestion("");
        setError("");
        inputRef.current?.focus();
    };

    const selectedWorkspace = workspaces.find(
        (workspace) => String(workspace.id) === workspaceId
    );

    const formatStatus = (status) => {
        if (status === "supported") return "Supported by evidence";

        if (status === "insufficient_evidence") {
            return "Insufficient evidence";
        }

        return status || "Answer generated";
    };

    return (
        <div className="chat-page">
            <div className="chat-header">
                <div>
                    <span className="chat-eyebrow">
                        EVIDENCE-FIRST POLICY DESK
                    </span>

                    <h1>AI Document Chat</h1>

                    <p>
                        Ask questions and receive answers grounded
                        in your uploaded documents.
                    </p>
                </div>

                <button
                    type="button"
                    className="chat-clear-button"
                    onClick={clearConversation}
                    disabled={sending || messages.length === 0}
                >
                    Clear conversation
                </button>
            </div>

            <div className="chat-workspace-panel">
                <div className="chat-workspace-info">
                    <span className="chat-workspace-icon">▣</span>

                    <div>
                        <label htmlFor="chat-workspace">
                            Selected workspace
                        </label>

                        <p>
                            {selectedWorkspace
                                ? selectedWorkspace.name
                                : "Choose a workspace"}
                        </p>
                    </div>
                </div>

                <select
                    id="chat-workspace"
                    value={workspaceId}
                    onChange={(event) =>
                        handleWorkspaceChange(event.target.value)
                    }
                    disabled={loadingWorkspaces || sending}
                >
                    {loadingWorkspaces && (
                        <option value="">Loading workspaces...</option>
                    )}

                    {!loadingWorkspaces && workspaces.length === 0 && (
                        <option value="">No workspaces available</option>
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

            {error && (
                <div className="chat-error" role="alert">
                    {error}
                </div>
            )}

            <div className="chat-conversation">
                {messages.length === 0 ? (
                    <div className="chat-empty-state">
                        <div className="chat-empty-icon">✦</div>

                        <h2>How can I help you today?</h2>

                        <p>
                            Ask a question about the documents
                            available in your selected workspace.
                        </p>

                        <div className="chat-suggestions">
                            <button
                                type="button"
                                onClick={() =>
                                    setQuestion(
                                        "Summarize the important policies in the uploaded documents."
                                    )
                                }
                                disabled={!workspaceId || sending}
                            >
                                Summarize uploaded policies
                            </button>

                            <button
                                type="button"
                                onClick={() =>
                                    setQuestion(
                                        "What are the important rules mentioned in the documents?"
                                    )
                                }
                                disabled={!workspaceId || sending}
                            >
                                Find important rules
                            </button>

                            <button
                                type="button"
                                onClick={() =>
                                    setQuestion(
                                        "Are there any conflicting policies in the documents?"
                                    )
                                }
                                disabled={!workspaceId || sending}
                            >
                                Check policy information
                            </button>
                        </div>
                    </div>
                ) : (
                    <div className="chat-message-list">
                        {messages.map((message) => (
                            <div
                                key={message.id}
                                className={`chat-message chat-message-${message.role}`}
                            >
                                <div className="chat-avatar">
                                    {message.role === "user"
                                        ? "You"
                                        : message.role === "error"
                                          ? "!"
                                          : "AI"}
                                </div>

                                <div className="chat-message-body">
                                    <div className="chat-message-author">
                                        {message.role === "user"
                                            ? "You"
                                            : message.role === "error"
                                              ? "Request error"
                                              : "AI Assistant"}
                                    </div>

                                    <div className="chat-message-content">
                                        {message.content}
                                    </div>

                                    {message.role === "assistant" && (
                                        <div className="chat-answer-details">
                                            <div
                                                className={`chat-status ${
                                                    message.status === "supported"
                                                        ? "chat-status-supported"
                                                        : "chat-status-insufficient"
                                                }`}
                                            >
                                                {formatStatus(message.status)}
                                            </div>

                                            <div className="chat-statistics">
                                                <span>
                                                    {message.uniqueEvidenceCount}
                                                    {" "}unique evidence passages
                                                </span>

                                                <span>
                                                    {message.duplicateEvidenceCount}
                                                    {" "}duplicates
                                                </span>

                                                <span>
                                                    Citations:{" "}
                                                    {message.citationsValid
                                                        ? "Valid"
                                                        : "Not validated"}
                                                </span>
                                            </div>

                                            {message.citations.length > 0 && (
                                                <div className="chat-citations">
                                                    <h4>Answer citations</h4>

                                                    <div className="chat-citation-list">
                                                        {message.citations.map(
                                                            (citation, index) => (
                                                                <span
                                                                    className="chat-citation-tag"
                                                                    key={`${citation}-${index}`}
                                                                >
                                                                    {citation}
                                                                </span>
                                                            )
                                                        )}
                                                    </div>
                                                </div>
                                            )}

                                            {message.evidence.length > 0 && (
                                                <details className="chat-evidence">
                                                    <summary>
                                                        View retrieved evidence (
                                                        {message.evidence.length})
                                                    </summary>

                                                    <div className="chat-evidence-list">
                                                        {message.evidence.map(
                                                            (item) => (
                                                                <div
                                                                    className="chat-evidence-item"
                                                                    key={item.evidence_id}
                                                                >
                                                                    <div className="chat-evidence-heading">
                                                                        <strong>
                                                                            {item.evidence_id}
                                                                        </strong>

                                                                        <span>
                                                                            Score:{" "}
                                                                            {Number(
                                                                                item.relevance_score
                                                                            ).toFixed(3)}
                                                                        </span>
                                                                    </div>

                                                                    <h5>
                                                                        {item.document_name}
                                                                    </h5>

                                                                    {item.section_title && (
                                                                        <p className="chat-evidence-section">
                                                                            {item.section_title}
                                                                        </p>
                                                                    )}

                                                                    <p className="chat-evidence-content">
                                                                        {item.content}
                                                                    </p>
                                                                </div>
                                                            )
                                                        )}
                                                    </div>
                                                </details>
                                            )}
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                )}

                {sending && (
                    <div className="chat-loading">
                        <div className="chat-loading-dots">
                            <span />
                            <span />
                            <span />
                        </div>

                        <span>
                            Retrieving evidence and generating an answer...
                        </span>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            <form className="chat-input-area" onSubmit={sendMessage}>
                <textarea
                    ref={inputRef}
                    value={question}
                    onChange={(event) => setQuestion(event.target.value)}
                    onKeyDown={(event) => {
                        if (
                            event.key === "Enter" &&
                            !event.shiftKey &&
                            !event.nativeEvent.isComposing
                        ) {
                            event.preventDefault();
                            sendMessage(event);
                        }
                    }}
                    placeholder="Ask a question about your documents..."
                    rows={2}
                    disabled={!workspaceId || sending}
                    maxLength={500}
                />

                <div className="chat-input-footer">
                    <span>
                        Evidence-grounded answers · Enter to send · Shift+Enter for a new line
                    </span>

                    <button
                        type="submit"
                        disabled={
                            !question.trim() ||
                            !workspaceId ||
                            sending
                        }
                    >
                        {sending ? "Generating..." : "Send"}
                        <span>➤</span>
                    </button>
                </div>
            </form>

            <p className="chat-disclaimer">
                Answers are generated from retrieved workspace evidence.
                Always review the cited source passages.
            </p>
        </div>
    );
}

export default Chat;