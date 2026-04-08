from unittest.mock import MagicMock, patch
from src.agents.extraction_agent import ExtractionAgent
from src.models import ContractChangeOutput


def _make_valid_output():
    return ContractChangeOutput(
        sections_changed=["Section 3.1"],
        topics_touched=["payment terms"],
        summary_of_the_change="Payment period extended from 30 to 60 days."
    )


@patch("src.agents.extraction_agent.ChatOpenAI")
def test_run_returns_contract_change_output(mock_openai):
    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_openai.return_value = mock_llm
    mock_llm.with_structured_output.return_value = mock_structured

    agent = ExtractionAgent()
    with patch.object(agent, "chain") as mock_chain:
        mock_chain.invoke.return_value = _make_valid_output()
        result = agent.run("context map", "original text", "amendment text")
    assert isinstance(result, ContractChangeOutput)


@patch("src.agents.extraction_agent.ChatOpenAI")
def test_run_passes_all_three_inputs_to_chain(mock_openai):
    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_openai.return_value = mock_llm
    mock_llm.with_structured_output.return_value = mock_structured

    agent = ExtractionAgent()
    with patch.object(agent, "chain") as mock_chain:
        mock_chain.invoke.return_value = _make_valid_output()
        agent.run("ctx", "orig", "amend")
    call_args = mock_chain.invoke.call_args[0][0]
    assert "ctx" in call_args["context"]
    assert "orig" in call_args["original"]
    assert "amend" in call_args["amendment"]


@patch("src.agents.extraction_agent.ChatOpenAI")
def test_chain_is_built_on_init(mock_openai):
    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_openai.return_value = mock_llm
    mock_llm.with_structured_output.return_value = mock_structured

    agent = ExtractionAgent()
    assert agent.chain is not None
