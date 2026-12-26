"""Calling agent: plays the menu and reads a keypress. No model is needed for a keypad."""

MENU = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."

REPLIES = {
    "confirm": "Thank you, your visit is noted. A few quick questions.",
    "cancel": "Your visit is cancelled. There is no charge. Thank you.",
    "reschedule": "Sure. Please tell us the time that suits you.",
    "wrong_key": "Sorry, that is not an option.",
    "no_answer": "(no answer)",
}
KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}


def classify_key(key: str | None) -> str:
    if key is None or not str(key).strip():
        return "no_answer"
    return KEYS.get(str(key).strip(), "wrong_key")
