from unittest.mock import MagicMock, patch
from src.agents.contextualization_agent import ContextualizationAgent


def test_run_returns_string():
    with patch("src.agents.contextualization_agent.ChatOpenAI"):
        agent = ContextualizationAgent()
        with patch.object(agent, "chain") as mock_chain:
            mock_chain.invoke.return_value = "CONTEXT MAP OUTPUT"
            result = agent.run("original text", "amendment text")
        assert result == "CONTEXT MAP OUTPUT"


def test_run_passes_both_texts_to_chain():
    with patch("src.agents.contextualization_agent.ChatOpenAI"):
        agent = ContextualizationAgent()
        with patch.object(agent, "chain") as mock_chain:
            mock_chain.invoke.return_value = "output"
            agent.run("orig", "amend")
        call_args = mock_chain.invoke.call_args[0][0]
        assert "orig" in call_args["original"]
        assert "amend" in call_args["amendment"]


def test_chain_is_built_on_init():
    with patch("src.agents.contextualization_agent.ChatOpenAI"):
        agent = ContextualizationAgent()
        assert agent.chain is not None
