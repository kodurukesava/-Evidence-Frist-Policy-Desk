import pytest

from backend.app.models.user import User
from backend.app.models.workspace import Workspace
from backend.app.services.auth_service import create_access_token


def auth_headers(user_id):
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def conflict_api_data(test_db):
    owner = User(
        full_name="Conflict API Owner",
        email="conflict-owner@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    outsider = User(
        full_name="Conflict API Outsider",
        email="conflict-outsider@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    test_db.add_all([owner, outsider])
    test_db.commit()

    workspace = Workspace(
        name="Conflict API Test Workspace",
        description="Workspace for conflict API tests",
        owner_id=owner.id,
    )

    test_db.add(workspace)
    test_db.commit()
    test_db.refresh(workspace)

    return {
        "owner": owner,
        "outsider": outsider,
        "workspace": workspace,
    }


def test_owner_can_get_potential_conflicts(
    client,
    conflict_api_data,
    monkeypatch,
):
    data = conflict_api_data

    evidence = [
        {
            "evidence_id": "DOC-1-VER-1-SEG-1",
            "document_id": 1,
            "document_name": "policy_a.txt",
            "content": (
                "Employees may carry forward unused leave days "
                "to the next calendar year."
            ),
        },
        {
            "evidence_id": "DOC-2-VER-1-SEG-2",
            "document_id": 2,
            "document_name": "policy_b.txt",
            "content": (
                "Employees cannot carry forward unused leave days "
                "to the next calendar year."
            ),
        },
    ]

    def mock_retrieve_evidence(db, workspace_id, query, limit=10):
        assert workspace_id == data["workspace"].id
        assert query == "unused leave carry forward"
        assert limit == 50
        return evidence

    monkeypatch.setattr(
        "backend.app.routes.evidence.retrieve_evidence",
        mock_retrieve_evidence,
    )

    response = client.get(
        f"/evidence/conflicts/{data['workspace'].id}",
        params={"query": "unused leave carry forward"},
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["workspace_id"] == data["workspace"].id
    assert result["query"] == "unused leave carry forward"
    assert result["total_evidence_compared"] == 2
    assert result["potential_conflict_count"] == 1
    assert len(result["conflicts"]) == 1
    assert result["conflicts"][0]["conflict_type"] == "permission"

    assert (
        result["conflicts"][0]["evidence_a"]["evidence_id"]
        == "DOC-1-VER-1-SEG-1"
    )
    assert (
        result["conflicts"][0]["evidence_b"]["evidence_id"]
        == "DOC-2-VER-1-SEG-2"
    )
    # DAY 45 - Explanation traceability API assertions

    conflict = result["conflicts"][0]
    trace = conflict["explanation_trace"]

    assert trace is not None

    assert trace["trace_id"]
    assert trace["detection_method"] == "opposing_permission_polarity"

    assert trace["evidence_ids"] == [
        "DOC-1-VER-1-SEG-1",
        "DOC-2-VER-1-SEG-2",
    ]

    assert trace["comparison_basis"]
    assert trace["scope_consideration"]
    assert trace["confidence_consideration"]

    assert trace["verification_required"] is True

    assert (
        conflict["resolution_recommendation"]["decision_status"]
        == "requires_authorized_review"
    )


def test_unauthenticated_user_cannot_get_conflicts(
    client,
    conflict_api_data,
):
    workspace_id = conflict_api_data["workspace"].id

    response = client.get(
        f"/evidence/conflicts/{workspace_id}",
        params={"query": "unused leave"},
    )

    assert response.status_code == 401


def test_outsider_cannot_get_workspace_conflicts(
    client,
    conflict_api_data,
):
    data = conflict_api_data

    response = client.get(
        f"/evidence/conflicts/{data['workspace'].id}",
        params={"query": "unused leave"},
        headers=auth_headers(data["outsider"].id),
    )

    assert response.status_code == 404


def test_empty_conflict_query_is_rejected(
    client,
    conflict_api_data,
):
    data = conflict_api_data

    response = client.get(
        f"/evidence/conflicts/{data['workspace'].id}",
        params={"query": ""},
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 422
