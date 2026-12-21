
import json
from unittest.mock import patch, MagicMock

import pytest

from backend.app.services.answer_generator import generate_grounded_answer


def make_evidence(evidence_id, content):
    return {
        "evidence_id": evidence_id,
        "document_id": evidence_id.split("-")[0],
        "document_name": "remote_work_policy.txt",
        "section_title": "Remote Work",
        "content": content,
    }


def mock_groq_response(payload):
    response = MagicMock()
    response.choices[0].message.content = json.dumps(payload)
    return response


def mock_groq_raw_response(content):
    response = MagicMock()
    response.choices[0].message.content = content
    return response


def test_empty_evidence_returns_insufficient_evidence():
    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create"
    ) as mock_groq:

        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is True
    mock_groq.assert_not_called()


def test_empty_question_raises_value_error():
    with pytest.raises(ValueError, match="Question cannot be empty"):
        generate_grounded_answer(
            question="   ",
            retrieved_evidence=[],
        )


def test_irrelevant_evidence_can_return_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must arrive at work on time.",
        )
    ]

    response = mock_groq_response({
        "status": "insufficient_evidence",
        "answer": "Insufficient evidence to answer this question.",
        "claims": [],
        "citations": [],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ) as mock_groq:

        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is True
    mock_groq.assert_called_once()


def test_supported_claim_returns_verified_answer():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": ["DOC-1-SEG-1"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "supported"
    assert result["answer"] == (
        "Employees may work remotely on Fridays."
    )
    assert result["citations"] == ["DOC-1-SEG-1"]
    assert result["citations_valid"] is True


def test_unsupported_claim_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees must submit expense reports within 30 days.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": ["DOC-1-SEG-1"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_invalid_claim_citation_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": ["DOC-INVALID"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_missing_claims_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "citations": ["DOC-1-SEG-1"],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_conflicting_claims_return_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": (
            "Employees may work remotely on Fridays. "
            "Employees may not work remotely on Fridays."
        ),
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": ["DOC-1-SEG-1"],
            },
            {
                "claim": "Employees may not work remotely on Fridays.",
                "citations": ["DOC-2-SEG-1"],
            },
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="Can employees work remotely on Fridays?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_uncited_conflicting_evidence_does_not_block_supported_answer():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        ),
        make_evidence(
            "DOC-2-SEG-1",
            "Employees may not work remotely on Fridays.",
        ),
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": ["DOC-1-SEG-1"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="Can employees work remotely on Fridays?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "supported"
    assert result["citations"] == ["DOC-1-SEG-1"]
    assert result["citations_valid"] is True


# DAY 32: ROBUSTNESS TESTS


def test_empty_groq_response_returns_insufficient_evidence():
    response = mock_groq_raw_response("")

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_invalid_json_returns_insufficient_evidence():
    response = mock_groq_raw_response("{invalid json")

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_non_dictionary_json_returns_insufficient_evidence():
    response = mock_groq_raw_response('["unexpected", "response"]')

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_invalid_status_returns_insufficient_evidence():
    response = mock_groq_response({
        "status": "approved",
        "answer": "Employees may work remotely.",
        "claims": [],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_missing_answer_returns_insufficient_evidence():
    response = mock_groq_response({
        "status": "supported",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": ["DOC-1-SEG-1"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_invalid_answer_type_returns_insufficient_evidence():
    response = mock_groq_response({
        "status": "supported",
        "answer": 123,
        "claims": [],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_malformed_claim_returns_insufficient_evidence():
    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [None],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="What is the remote work policy?",
            retrieved_evidence=[
                make_evidence(
                    "DOC-1-SEG-1",
                    "Employees may work remotely on Fridays.",
                )
            ],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False

# DAY 33: CLAIM SCHEMA AND API FAILURE TESTS


def test_missing_claim_text_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "citations": ["DOC-1-SEG-1"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_empty_claim_text_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "   ",
                "citations": ["DOC-1-SEG-1"],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_missing_claim_citations_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_claim_citations_wrong_type_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": "DOC-1-SEG-1",
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_empty_claim_citations_returns_insufficient_evidence():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    response = mock_groq_response({
        "status": "supported",
        "answer": "Employees may work remotely on Fridays.",
        "claims": [
            {
                "claim": "Employees may work remotely on Fridays.",
                "citations": [],
            }
        ],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=response,
    ):
        result = generate_grounded_answer(
            question="When can employees work remotely?",
            retrieved_evidence=evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is False


def test_groq_api_exception_propagates():
    evidence = [
        make_evidence(
            "DOC-1-SEG-1",
            "Employees may work remotely on Fridays.",
        )
    ]

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        side_effect=RuntimeError("Groq API unavailable"),
    ):
        with pytest.raises(
            RuntimeError,
            match="Groq API unavailable",
        ):
            generate_grounded_answer(
                question="When can employees work remotely?",
                retrieved_evidence=evidence,
            )
