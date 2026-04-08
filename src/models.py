from typing import List
from pydantic import BaseModel, Field


class ContractChangeOutput(BaseModel):
    sections_changed: List[str] = Field(
        description="Identifiers of contract sections that were modified."
    )
    topics_touched: List[str] = Field(
        description="Legal or commercial categories affected by the changes."
    )
    summary_of_the_change: str = Field(
        description="Detailed narrative description of all changes introduced by the amendment."
    )
