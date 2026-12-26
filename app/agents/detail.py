"""Detail agent: free text in Hindi or English to structured JSON.

The model does the extraction. Two things are too important to leave to a model, so fixed
patterns can switch them ON (never off): safety risks and "do not call me".
"""
import re

from .. import llm
from ..schemas import Extraction

URGENT = re.compile(
    r"burn(ing|t)?\b.{0,20}smell|smell.{0,20}burn|smoke|spark|electric shock|gas leak|on fire|"
    r"जल(ने)? ?(की )?(बदबू|गंध)|धुआं|धुआँ|चिंगारी|करंट|jalne ki|dhuan|chingari|current lag",
    re.IGNORECASE,
)
DO_NOT_CALL = re.compile(
    r"(do not|don'?t|stop|never) (call|calling|phone)|"
    r"(call|phone) (मत|नहीं) (करो|करना|कीजिए)|(call|phone) mat (karo|karna|kijiye)",
    re.IGNORECASE,
)

QUESTIONS = (
    "Please tell us the problem with your {appliance}, a landmark near your address, "
    "and the time slot you prefer."
)


def apply_safety_rules(reply: str, data: Extraction) -> Extraction:
    if URGENT.search(reply):
        data.urgent = True
    if DO_NOT_CALL.search(reply):
        data.do_not_call = True
    return data


def extract_details(reply: str) -> Extraction:
    return apply_safety_rules(reply, llm.extract(reply))
