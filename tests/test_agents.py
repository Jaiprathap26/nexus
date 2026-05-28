import pytest
from unittest.mock import patch, MagicMock
from agents.proposal_agent import generate_proposal
from utils.schemas import ProposalOutput

@patch("agents.proposal_agent.client.chat.completions.create")
def test_generate_proposal_success(mock_create):
    mock_response = MagicMock()
    mock_response.choices[0].message.content = '''
    {
        "executive_summary": "Test",
        "scope_of_work": "Test",
        "deliverables": [],
        "timeline_breakdown": [],
        "investment": {"total": "10", "payment_schedule": "", "whats_included": ""},
        "terms": "",
        "next_steps": ""
    }
    '''
    mock_response.usage.total_tokens = 100
    mock_create.return_value = mock_response

    result = generate_proposal("Acme", "Web", "$10", "1 week")
    
    assert isinstance(result, ProposalOutput)
    assert result.executive_summary == "Test"
    mock_create.assert_called_once()

@patch("agents.proposal_agent.client.chat.completions.create")
def test_generate_proposal_retries_on_invalid_json(mock_create):
    mock_response_invalid = MagicMock()
    mock_response_invalid.choices[0].message.content = "Invalid JSON"
    
    mock_response_valid = MagicMock()
    mock_response_valid.choices[0].message.content = '''
    {
        "executive_summary": "Test",
        "scope_of_work": "Test",
        "deliverables": [],
        "timeline_breakdown": [],
        "investment": {"total": "10", "payment_schedule": "", "whats_included": ""},
        "terms": "",
        "next_steps": ""
    }
    '''
    mock_response_valid.usage.total_tokens = 100
    
    mock_create.side_effect = [mock_response_invalid, mock_response_valid]

    result = generate_proposal("Acme", "Web", "$10", "1 week")
    
    assert isinstance(result, ProposalOutput)
    assert mock_create.call_count == 2
