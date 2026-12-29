
import pytest

from backend.app.models.user import User
from backend.app.models.workspace import Workspace
from backend.app.models.document import Document
from backend.app.models.document_version import DocumentVersion
from backend.app.models.document_segment import DocumentSegment
from backend.app.services.auth_service import create_access_token


def auth_headers(user_id):
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def evidence_detail_data(test_db):
    owner = User(
        full_name="Evidence Detail Owner",
        email="evidence-detail-owner@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    outsider = User(
        full_name="Evidence Detail Outsider",
        email="evidence-detail-outsider@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    test_db.add_all([owner, outsider])
    test_db.commit()

    workspace = Workspace(
        name="Evidence Detail Workspace",
        description="Workspace for evidence detail tests",
        owner_id=owner.id,
    )

    test_db.add(workspace)
    test_db.commit()

    document = Document(
        workspace_id=workspace.id,
        uploaded_by_id=owner.id,
        original_filename="leave_policy.txt",
        stored_filename="leave_policy.txt",
        file_type="txt",
        file_size=100,
        status="processed",
        extracted_text="Employees may carry forward unused leave.",
    )

    test_db.add(document)
    test_db.commit()

    version = DocumentVersion(
        document_id=document.id,
        version_number=1,
        storage_path="test/leave_policy.txt",
        is_current=True,
    )

    test_db.add(version)
    test_db.commit()

    segment = DocumentSegment(
        document_version_id=version.id,
        segment_index=0,
        segment_type="text",
        section_title="Leave Carry Forward",
        content="Employees may carry forward unused leave days.",
        page_number=2,
    )

    test_db.add(segment)
    test_db.commit()

    return {
        "owner": owner,
        "outsider": outsider,
        "workspace": workspace,
        "document": document,
        "version": version,
        "segment": segment,
    }


def evidence_detail_url(data):
    return (
        f"/documents/{data['document'].id}"
        f"/versions/{data['version'].id}"
        f"/segments/{data['segment'].id}"
    )


def test_owner_can_retrieve_exact_evidence_segment(
    client,
    evidence_detail_data,
):
    data = evidence_detail_data

    response = client.get(
        evidence_detail_url(data),
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["evidence_id"] == (
        f"DOC-{data['document'].id}"
        f"-VER-{data['version'].id}"
        f"-SEG-{data['segment'].id}"
    )
    assert result["document_name"] == "leave_policy.txt"
    assert result["version_number"] == 1
    assert result["is_current_version"] is True
    assert result["section_title"] == "Leave Carry Forward"
    assert result["content"] == (
        "Employees may carry forward unused leave days."
    )
    assert result["page_number"] == 2


def test_outsider_cannot_discover_evidence_segment(
    client,
    evidence_detail_data,
):
    data = evidence_detail_data

    response = client.get(
        evidence_detail_url(data),
        headers=auth_headers(data["outsider"].id),
    )

    # Existing workspace security policy returns 404
    # when a user does not have access to a workspace.
    assert response.status_code == 404


def test_missing_document_returns_404(
    client,
    evidence_detail_data,
):
    data = evidence_detail_data

    response = client.get(
        (
            f"/documents/999999"
            f"/versions/{data['version'].id}"
            f"/segments/{data['segment'].id}"
        ),
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 404


def test_version_from_another_document_is_rejected(
    client,
    test_db,
    evidence_detail_data,
):
    data = evidence_detail_data

    other_document = Document(
        workspace_id=data["workspace"].id,
        uploaded_by_id=data["owner"].id,
        original_filename="other_policy.txt",
        stored_filename="other_policy.txt",
        file_type="txt",
        file_size=50,
        status="processed",
        extracted_text="Different policy.",
    )

    test_db.add(other_document)
    test_db.commit()

    other_version = DocumentVersion(
        document_id=other_document.id,
        version_number=1,
        storage_path="test/other_policy.txt",
        is_current=True,
    )

    test_db.add(other_version)
    test_db.commit()

    response = client.get(
        (
            f"/documents/{data['document'].id}"
            f"/versions/{other_version.id}"
            f"/segments/{data['segment'].id}"
        ),
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 404


def test_segment_from_another_version_is_rejected(
    client,
    test_db,
    evidence_detail_data,
):
    data = evidence_detail_data

    other_version = DocumentVersion(
        document_id=data["document"].id,
        version_number=2,
        storage_path="test/leave_policy_v2.txt",
        is_current=False,
    )

    test_db.add(other_version)
    test_db.commit()

    response = client.get(
        (
            f"/documents/{data['document'].id}"
            f"/versions/{other_version.id}"
            f"/segments/{data['segment'].id}"
        ),
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 404


def test_evidence_detail_requires_authentication(
    client,
    evidence_detail_data,
):
    response = client.get(
        evidence_detail_url(evidence_detail_data)
    )

    assert response.status_code == 401
