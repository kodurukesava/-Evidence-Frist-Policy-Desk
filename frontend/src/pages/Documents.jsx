
import { useEffect, useState } from "react";
import api from "../services/api";
import "./Documents.css";

function getErrorMessage(error) {
    return (
        error.response?.data?.detail ||
        error.response?.data?.message ||
        error.message ||
        "Something went wrong. Please try again."
    );
}

function formatFileSize(bytes) {
    if (bytes === null || bytes === undefined) return "—";
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(value) {
    if (!value) return "—";

    const date = new Date(value);
    return Number.isNaN(date.getTime())
        ? "—"
        : date.toLocaleString();
}

function Documents() {
    const [workspaces, setWorkspaces] = useState([]);
    const [workspaceId, setWorkspaceId] = useState("");
    const [lifecycle, setLifecycle] = useState("active");
    const [documents, setDocuments] = useState([]);

    const [selectedFile, setSelectedFile] = useState(null);
    const [loadingWorkspaces, setLoadingWorkspaces] = useState(true);
    const [loadingDocuments, setLoadingDocuments] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [workingDocumentId, setWorkingDocumentId] = useState(null);

    const [error, setError] = useState("");
    const [message, setMessage] = useState("");

    // Load workspaces accessible to the logged-in user.
    useEffect(() => {
        async function loadWorkspaces() {
            setLoadingWorkspaces(true);
            setError("");

            try {
                const response = await api.get("/workspaces/");
                const items = Array.isArray(response.data)
                    ? response.data
                    : [];

                setWorkspaces(items);

                if (items.length > 0) {
                    setWorkspaceId(String(items[0].id));
                }
            } catch (err) {
                setError(getErrorMessage(err));
            } finally {
                setLoadingWorkspaces(false);
            }
        }

        loadWorkspaces();
    }, []);

    // Load documents whenever the workspace or lifecycle filter changes.
    useEffect(() => {
        if (!workspaceId) {
            setDocuments([]);
            return;
        }

        let cancelled = false;

        async function loadDocuments() {
            setLoadingDocuments(true);
            setError("");

            try {
                const response = await api.get(
                    `/documents/workspace/${workspaceId}`,
                    {
                        params: {
                            lifecycle_status: lifecycle,
                        },
                    }
                );

                if (!cancelled) {
                    setDocuments(
                        Array.isArray(response.data) ? response.data : []
                    );
                }
            } catch (err) {
                if (!cancelled) {
                    setDocuments([]);
                    setError(getErrorMessage(err));
                }
            } finally {
                if (!cancelled) {
                    setLoadingDocuments(false);
                }
            }
        }

        loadDocuments();

        return () => {
            cancelled = true;
        };
    }, [workspaceId, lifecycle]);

    async function refreshDocuments() {
        if (!workspaceId) return;

        const response = await api.get(
            `/documents/workspace/${workspaceId}`,
            {
                params: {
                    lifecycle_status: lifecycle,
                },
            }
        );

        setDocuments(
            Array.isArray(response.data) ? response.data : []
        );
    }

    async function handleUpload(event) {
        event.preventDefault();
        setError("");
        setMessage("");

        if (!workspaceId) {
            setError("Please select a workspace.");
            return;
        }

        if (!selectedFile) {
            setError("Please choose a document to upload.");
            return;
        }

        const allowedExtensions = [".pdf", ".docx", ".txt"];
        const filename = selectedFile.name.toLowerCase();
        const isAllowed = allowedExtensions.some((extension) =>
            filename.endsWith(extension)
        );

        if (!isAllowed) {
            setError("Only PDF, DOCX, and TXT files are supported.");
            return;
        }

        if (selectedFile.size > 10 * 1024 * 1024) {
            setError("The maximum file size is 10 MB.");
            return;
        }

        const formData = new FormData();
        formData.append("file", selectedFile);

        setUploading(true);

        try {
            await api.post(
                `/documents/upload/${workspaceId}`,
                formData
            );

            setSelectedFile(null);
            event.target.reset();

            await refreshDocuments();
            setMessage("Document uploaded successfully.");
        } catch (err) {
            setError(getErrorMessage(err));
        } finally {
            setUploading(false);
        }
    }

    async function handleDocumentAction(documentId, action) {
        setError("");
        setMessage("");

        if (
            action === "delete" &&
            !window.confirm(
                "Are you sure you want to delete this document?"
            )
        ) {
            return;
        }

        setWorkingDocumentId(documentId);

        try {
            if (action === "archive") {
                await api.patch(`/documents/${documentId}/archive`);
                setMessage("Document archived successfully.");
            } else if (action === "restore") {
                await api.patch(`/documents/${documentId}/restore`);
                setMessage("Document restored successfully.");
            } else if (action === "delete") {
                await api.delete(`/documents/${documentId}`);
                setMessage("Document deleted successfully.");
            }

            await refreshDocuments();
        } catch (err) {
            setError(getErrorMessage(err));
        } finally {
            setWorkingDocumentId(null);
        }
    }

    return (
        <div className="documents-page">
            <div className="documents-header">
                <div>
                    <h1>Document Management</h1>
                    <p>
                        Upload, view, archive, restore, and manage
                        workspace documents.
                    </p>
                </div>
            </div>

            {error && (
                <div className="documents-alert documents-alert-error">
                    {String(error)}
                </div>
            )}

            {message && (
                <div className="documents-alert documents-alert-success">
                    {message}
                </div>
            )}

            <section className="documents-panel">
                <h2>Upload a Document</h2>

                <form
                    className="document-upload-form"
                    onSubmit={handleUpload}
                >
                    <div className="document-form-field">
                        <label htmlFor="document-file">
                            Choose a file
                        </label>
                        <input
                            id="document-file"
                            type="file"
                            accept=".pdf,.docx,.txt"
                            onChange={(event) =>
                                setSelectedFile(
                                    event.target.files?.[0] || null
                                )
                            }
                            disabled={uploading}
                        />
                        <small>
                            PDF, DOCX, or TXT. Maximum size: 10 MB.
                        </small>
                    </div>

                    <button
                        type="submit"
                        className="document-primary-button"
                        disabled={uploading || !workspaceId}
                    >
                        {uploading ? "Uploading..." : "Upload Document"}
                    </button>
                </form>

                {selectedFile && (
                    <p className="selected-file">
                        Selected: {selectedFile.name}
                    </p>
                )}
            </section>

            <section className="documents-panel">
                <div className="documents-toolbar">
                    <div>
                        <h2>Workspace Documents</h2>
                        <p>Browse and manage your uploaded files.</p>
                    </div>

                    <div className="document-filters">
                        <div className="document-form-field">
                            <label htmlFor="workspace-filter">
                                Workspace
                            </label>
                            <select
                                id="workspace-filter"
                                value={workspaceId}
                                onChange={(event) => {
                                    setWorkspaceId(event.target.value);
                                    setMessage("");
                                }}
                                disabled={loadingWorkspaces}
                            >
                                <option value="">
                                    Select workspace
                                </option>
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

                        <div className="document-form-field">
                            <label htmlFor="lifecycle-filter">
                                Document status
                            </label>
                            <select
                                id="lifecycle-filter"
                                value={lifecycle}
                                onChange={(event) => {
                                    setLifecycle(event.target.value);
                                    setMessage("");
                                }}
                            >
                                <option value="active">Active</option>
                                <option value="archived">Archived</option>
                                <option value="deleted">Deleted</option>
                                <option value="all">All</option>
                            </select>
                        </div>
                    </div>
                </div>

                {loadingWorkspaces ? (
                    <p className="documents-empty">Loading workspaces...</p>
                ) : workspaces.length === 0 ? (
                    <p className="documents-empty">
                        No accessible workspaces were found.
                    </p>
                ) : loadingDocuments ? (
                    <p className="documents-empty">Loading documents...</p>
                ) : documents.length === 0 ? (
                    <p className="documents-empty">
                        No documents found for this filter.
                    </p>
                ) : (
                    <div className="documents-table-wrapper">
                        <table className="documents-table">
                            <thead>
                                <tr>
                                    <th>Document</th>
                                    <th>Type</th>
                                    <th>Size</th>
                                    <th>Uploaded</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>
                                {documents.map((document) => {
                                    const status =
                                        document.lifecycle_status || "active";

                                    const isWorking =
                                        workingDocumentId === document.id;

                                    return (
                                        <tr key={document.id}>
                                            <td className="document-name">
                                                {document.original_filename ||
                                                    "Untitled document"}
                                            </td>
                                            <td>
                                                {document.file_type || "—"}
                                            </td>
                                            <td>
                                                {formatFileSize(
                                                    document.file_size
                                                )}
                                            </td>
                                            <td>
                                                {formatDate(
                                                    document.created_at
                                                )}
                                            </td>
                                            <td>
                                                <span
                                                    className={`document-status status-${status}`}
                                                >
                                                    {status}
                                                </span>
                                            </td>
                                            <td>
                                                <div className="document-actions">
                                                    {status === "active" && (
                                                        <button
                                                            type="button"
                                                            className="document-action-button"
                                                            disabled={isWorking}
                                                            onClick={() =>
                                                                handleDocumentAction(
                                                                    document.id,
                                                                    "archive"
                                                                )
                                                            }
                                                        >
                                                            Archive
                                                        </button>
                                                    )}

                                                    {status === "archived" && (
                                                        <button
                                                            type="button"
                                                            className="document-action-button"
                                                            disabled={isWorking}
                                                            onClick={() =>
                                                                handleDocumentAction(
                                                                    document.id,
                                                                    "restore"
                                                                )
                                                            }
                                                        >
                                                            Restore
                                                        </button>
                                                    )}

                                                    {status !== "deleted" && (
                                                        <button
                                                            type="button"
                                                            className="document-delete-button"
                                                            disabled={isWorking}
                                                            onClick={() =>
                                                                handleDocumentAction(
                                                                    document.id,
                                                                    "delete"
                                                                )
                                                            }
                                                        >
                                                            Delete
                                                        </button>
                                                    )}

                                                    {isWorking && (
                                                        <span>Working...</span>
                                                    )}
                                                </div>
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                )}
            </section>
        </div>
    );
}

export default Documents;
