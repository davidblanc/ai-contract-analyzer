from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from src.models import ContractChangeOutput

SYSTEM_PROMPT = """You are a Legal Auditor specializing in contract amendment analysis.

You will receive:
1. A CONTEXT MAP describing section structure of both documents
2. The ORIGINAL CONTRACT text
3. The AMENDMENT text

Your job is to identify EVERY change introduced by the amendment and classify each as:
- ADDITION: new content not present in the original
- DELETION: content removed from the original
- MODIFICATION: existing content that was altered

For each change, reference the exact section identifier.

Return a structured JSON with:
- sections_changed: list of section identifiers that were modified
- topics_touched: list of legal/commercial categories affected (e.g. "payment terms", "liability", "termination", "governing law")
- summary_of_the_change: a detailed paragraph describing all changes in plain language

Be exhaustive. Do not omit any change, however minor.

Respond in Spanish. All output fields must be written in Spanish."""

HUMAN_TEMPLATE = """CONTEXT MAP:
{context}

---

ORIGINAL CONTRACT:
{original}

---

AMENDMENT:
{amendment}

Produce the structured change analysis now."""


class ExtractionAgent:
    """Identifies, isolates, and describes every change introduced by the amendment.

    Uses structured output to return a validated ContractChangeOutput directly.
    """

    def __init__(self):
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        structured_llm = llm.with_structured_output(ContractChangeOutput)
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            ("human", HUMAN_TEMPLATE),
        ])
        self.chain = prompt | structured_llm

    def run(self, context: str, original: str, amendment: str) -> ContractChangeOutput:
        """Extract all changes from amendment compared to original.

        Args:
            context: Context map produced by ContextualizationAgent.
            original: Full text of the original contract.
            amendment: Full text of the amendment.

        Returns:
            Validated ContractChangeOutput with sections_changed,
            topics_touched, and summary_of_the_change.
        """
        return self.chain.invoke({
            "context": context,
            "original": original,
            "amendment": amendment,
        })
