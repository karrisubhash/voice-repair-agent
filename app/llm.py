"""All model calls go through LangChain, so LangSmith traces them."""
from functools import lru_cache

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from . import config
from .schemas import Extraction, FaqAnswer

EXTRACT_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You turn one reply from a home appliance repair customer into JSON. The reply may be "
     "in English, Hindi (Devanagari) or Hinglish.\n"
     "Slots: 09-11 (9 to 11 am), 11-13 (11 am to 1 pm), 14-16 (2 to 4 pm), 16-18 (4 to 6 pm).\n"
     "Always write appliance_problem and landmark in English, translating if needed. "
     "Copy time_words as the customer said them.\n"
     "Never guess. Use null when the customer did not say it. If the time could fall in more "
     "than one slot, or is hedged ('maybe', 'sometime', 'after lunch', 'evening'), set "
     "time_is_vague=true and preferred_slot=null.\n"
     "Set question only if the customer is asking something."),
    ("human", "{reply}"),
])

FAQ_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "Answer the customer's question using ONLY the context. If the context does not fully "
     "answer it (for example the total cost of a repair that needs inspection), set "
     "answerable=false. Never estimate a price.\n\nContext:\n{context}"),
    ("human", "{question}"),
])


@lru_cache(maxsize=1)
def _model() -> ChatGroq:
    return ChatGroq(model=config.MODEL, temperature=0, max_retries=3, timeout=30)


def extract(reply: str) -> Extraction:
    chain = EXTRACT_PROMPT | _model().with_structured_output(Extraction)
    return chain.with_config(run_name="detail_extraction").invoke({"reply": reply})


def answer_from_context(question: str, context: str) -> FaqAnswer:
    chain = FAQ_PROMPT | _model().with_structured_output(FaqAnswer)
    return chain.with_config(run_name="faq_answer").invoke(
        {"question": question, "context": context}
    )
