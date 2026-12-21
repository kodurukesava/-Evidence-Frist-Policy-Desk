
import json
from unittest.mock import patch, MagicMock

from backend.app.services.answer_generator import generate_grounded_answer


def test_empty_evidence_returns_insufficient_evidence():
    question = "What is the remote work reimbursement policy?"

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create"
    ) as mock_groq:

        result = generate_grounded_answer(
            question=question,
            retrieved_evidence=[],
        )

    assert result["status"] == "insufficient_evidence"
    assert result["answer"] == (
        "Insufficient evidence to answer this question."
    )
    assert result["citations"] == []
    assert result["citations_valid"] is True

    mock_groq.assert_not_called()


def test_empty_question_raises_value_error():
    try:
        generate_grounded_answer(
            question="   ",
            retrieved_evidence=[],
        )
    except ValueError as exc:
        assert str(exc) == "Question cannot be empty."
    else:
        raise AssertionError("Expected ValueError was not raised.")


def test_irrelevant_evidence_can_return_insufficient_evidence():
    question = "What is the remote work reimbursement policy?"

    irrelevant_evidence = [
        {
            "evidence_id": "DOC-7-VER-1-SEG-1",
            "document_name": "attendance_policy.txt",
            "section_title": "Attendance",
            "content": (
                "Employees must arrive at work on time "
                "and inform their manager when taking leave."
            ),
        }
    ]

    mock_response = MagicMock()
    mock_response.choices[0].message.content = json.dumps({
        "status": "insufficient_evidence",
        "answer": "Insufficient evidence to answer this question.",
        "citations": [],
    })

    with patch(
        "backend.app.services.answer_generator.client.chat.completions.create",
        return_value=mock_response,
    ) as mock_groq:

        result = generate_grounded_answer(
            question=question,
            retrieved_evidence=irrelevant_evidence,
        )

    assert result["status"] == "insufficient_evidence"
    assert result["citations"] == []
    assert result["citations_valid"] is True

    mock_groq.assert_called_once()
