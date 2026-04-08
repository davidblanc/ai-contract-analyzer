import pytest
from pydantic import ValidationError
from src.models import ContractChangeOutput


def test_valid_output():
    data = {
        "sections_changed": ["Section 3.1", "Section 5"],
        "topics_touched": ["payment terms", "termination"],
        "summary_of_the_change": "Payment period extended from 30 to 60 days."
    }
    result = ContractChangeOutput.model_validate(data)
    assert result.sections_changed == ["Section 3.1", "Section 5"]
    assert result.topics_touched == ["payment terms", "termination"]
    assert result.summary_of_the_change == "Payment period extended from 30 to 60 days."


def test_missing_field_raises():
    with pytest.raises(ValidationError):
        ContractChangeOutput.model_validate({
            "sections_changed": ["Section 1"],
            "topics_touched": ["liability"]
            # missing summary_of_the_change
        })


def test_wrong_type_raises():
    with pytest.raises(ValidationError):
        ContractChangeOutput.model_validate({
            "sections_changed": "not a list",
            "topics_touched": ["liability"],
            "summary_of_the_change": "Some change."
        })
