from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_openai import ChatOpenAI

SYSTEM_PROMPT = """You are a Senior Legal Analyst specializing in contract comparison.

Your task is to build a CONTEXT MAP by analyzing two contract versions side by side.

For each section in both documents, produce:
1. Section identifier and title from the original
2. Corresponding section in the amendment (if it exists)
3. One-line description of the block's legal purpose
4. Whether the section appears: PRESENT IN BOTH / ONLY IN ORIGINAL / ONLY IN AMENDMENT

Do NOT extract specific changes yet — only map the structure.
Format your output as a structured list. Be precise and exhaustive.

Respond in Spanish. All output fields must be written in Spanish."""

HUMAN_TEMPLATE = """ORIGINAL CONTRACT:
{original}

---

AMENDMENT:
{amendment}

Produce the complete context map now."""


class ContextualizationAgent:
    """Analyzes both contract texts and builds a structural context map.

    This agent does NOT identify changes — it only maps section
    correspondences and block purposes as input for the ExtractionAgent.
    """

    def __init__(self):
        llm = ChatOpenAI(model="gpt-4o", temperature=0)
        prompt = ChatPromptTemplate.from_messages([
            ("system", SYSTEM_PROMPT),
            ("human", HUMAN_TEMPLATE),
        ])
        self.chain = prompt | llm | StrOutputParser()

    def run(self, original: str, amendment: str) -> str:
        """Build a structural context map from both contract texts.

        Args:
            original: Full text of the original contract.
            amendment: Full text of the amendment.

        Returns:
            Structured text mapping sections, correspondences, and purposes.
        """
        return self.chain.invoke({
            "original": original,
            "amendment": amendment,
        })
