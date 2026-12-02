"""Pick the refusal message in the language of the question.

The model doesn't always reply in the right language when it refuses, so the
code chooses a fixed message instead: Filipino/Taglish questions get Filipino.
"""

import re

REFUSAL_EN = "I couldn't find support for this in your documents."
REFUSAL_TL = "Wala akong nakitang sagot dito sa mga dokumento mo."

# Common Filipino words that rarely appear in English questions.
FILIPINO_WORDS = {
    "ang", "ng", "mga", "sa", "ba", "po", "ano", "paano", "saan", "magkano", "ilan",
    "kailan", "bakit", "sino", "alin", "kung", "para", "yung", "ito", "iyan", "ako",
    "ko", "mo", "natin", "namin", "hindi", "wala", "meron", "kailangan", "pwede",
}


def is_filipino(text: str) -> bool:
    words = set(re.findall(r"[a-zñ]+", text.lower()))
    return bool(words & FILIPINO_WORDS)


def refusal_message(question: str) -> str:
    return REFUSAL_TL if is_filipino(question) else REFUSAL_EN
