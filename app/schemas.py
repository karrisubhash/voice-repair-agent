"""The structured JSON that the detail agent produces from a customer's words."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

Slot = Literal["09-11", "11-13", "14-16", "16-18"]


class Extraction(BaseModel):
    appliance_problem: Optional[str] = Field(None, description="The fault, in short English")
    landmark: Optional[str] = Field(None, description="Address landmark, in English letters")
    preferred_slot: Optional[Slot] = Field(
        None, description="Only if the customer named a time that falls in exactly one slot"
    )
    time_is_vague: bool = Field(
        False, description="True for 'after lunch maybe', 'sometime', 'evening if possible'"
    )
    time_words: Optional[str] = Field(None, description="The customer's own words about time")
    not_available: bool = Field(False, description="Customer says they will not be home")
    urgent: bool = Field(False, description="Safety risk: burning smell, smoke, sparks, shock, gas")
    do_not_call: bool = Field(False, description="Customer asks not to be called again")
    question: Optional[str] = Field(
        None, description="A question the customer asked, translated to English"
    )
    language: Literal["en", "hi"] = "en"


class FaqAnswer(BaseModel):
    answerable: bool = Field(description="True only if the context fully answers the question")
    answer: str = Field(description="Short answer from the context only; empty if not answerable")
