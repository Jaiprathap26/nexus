import pytest
from pydantic import ValidationError
from utils.schemas import ProposalOutput, TimelinePhase, Investment

def test_proposal_schema_valid():
    valid_data = {
        "executive_summary": "Test summary",
        "scope_of_work": "Test scope",
        "deliverables": ["Code", "Docs"],
        "timeline_breakdown": [
            {"phase": "Phase 1", "duration": "1 week", "tasks": "Planning"}
        ],
        "investment": {
            "total": "$100",
            "payment_schedule": "100% upfront",
            "whats_included": "Everything"
        },
        "terms": "Net 30",
        "next_steps": "Sign here"
    }
    proposal = ProposalOutput(**valid_data)
    assert proposal.executive_summary == "Test summary"
    assert len(proposal.deliverables) == 2

def test_proposal_schema_invalid():
    invalid_data = {
        "executive_summary": "Test summary"
        # missing fields
    }
    with pytest.raises(ValidationError):
        ProposalOutput(**invalid_data)
