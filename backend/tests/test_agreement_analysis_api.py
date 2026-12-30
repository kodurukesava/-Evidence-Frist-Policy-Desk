
import pytest

from backend.app.models.user import User
from backend.app.models.workspace import Workspace
from backend.app.services.auth_service import create_access_token


def auth_headers(user_id):
    token = create_access_token(user_id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def agreement_api_data(test_db):
    owner = User(
        full_name="Agreement API Owner",
        email="agreement-owner@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    outsider = User(
        full_name="Agreement API Outsider",
        email="agreement-outsider@example.com",
        hashed_password="test-hash",
        is_active=True,
    )

    test_db.add_all([owner, outsider])
    test_db.commit()

    workspace = Workspace(
        name="Agreement API Test Workspace",
        description="Workspace for agreement API tests",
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


def test_owner_can_get_potential_agreements(
    client,
    agreement_api_data,
    monkeypatch,
):
    data = agreement_api_data

    evidence = [
        {
            "evidence_id": "DOC-1-VER-1-SEG-1",
            "document_id": 1,
            "document_name": "policy_a.txt",
            "content": (
                "Employees may work remotely on Fridays."
            ),
        },
        {
            "evidence_id": "DOC-2-VER-1-SEG-2",
            "document_id": 2,
            "document_name": "policy_b.txt",
            "content": (
                "Employees are permitted to work remotely on Fridays."
            ),
        },
    ]

    def mock_retrieve_evidence(db, workspace_id, query, limit=10):
        assert workspace_id == data["workspace"].id
        assert query == "remote work Fridays"
        assert limit == 50
        return evidence

    monkeypatch.setattr(
        "backend.app.routes.evidence.retrieve_evidence",
        mock_retrieve_evidence,
    )

    response = client.get(
        f"/evidence/agreements/{data['workspace'].id}",
        params={"query": "remote work Fridays"},
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 200

    result = response.json()

    assert result["workspace_id"] == data["workspace"].id
    assert result["query"] == "remote work Fridays"
    assert result["total_evidence_compared"] == 2
    assert result["agreement_count"] == 1
    assert len(result["agreements"]) == 1

    agreement = result["agreements"][0]

    assert agreement["agreement_type"] == "permission"
    assert agreement["status"] == "potential_agreement"
    assert agreement["evidence_a"]["evidence_id"] == "DOC-1-VER-1-SEG-1"
    assert agreement["evidence_b"]["evidence_id"] == "DOC-2-VER-1-SEG-2"
    assert agreement["reason"]
    assert agreement["confidence_limitation"]


def test_unauthenticated_user_cannot_get_agreements(
    client,
    agreement_api_data,
):
    workspace_id = agreement_api_data["workspace"].id

    response = client.get(
        f"/evidence/agreements/{workspace_id}",
        params={"query": "remote work"},
    )

    assert response.status_code == 401


def test_outsider_cannot_get_workspace_agreements(
    client,
    agreement_api_data,
):
    data = agreement_api_data

    response = client.get(
        f"/evidence/agreements/{data['workspace'].id}",
        params={"query": "remote work"},
        headers=auth_headers(data["outsider"].id),
    )

    assert response.status_code == 404


def test_empty_agreement_query_is_rejected(
    client,
    agreement_api_data,
):
    data = agreement_api_data

    response = client.get(
        f"/evidence/agreements/{data['workspace'].id}",
        params={"query": ""},
        headers=auth_headers(data["owner"].id),
    )

    assert response.status_code == 422
