"""Entity Linker Agent — pulls candidate entity names/aliases out of a user's
question, which retrieval.py then fuzzy-matches against real graph node names
to find seed entities to traverse from.
"""
import json
import re
from src.llm import get_llm

_llm = get_llm(temperature=0.0)

SYSTEM_PROMPT = """Read the user's question and list the named entities it refers to \
— people, organizations, places, products, or concepts that might exist as nodes in a \
knowledge graph. Include names mentioned directly and clear pronoun/reference \
resolutions if unambiguous from the question alone.

Output ONLY a JSON array of strings, nothing else, e.g.:
["Marie Curie", "Nobel Prize"]

If the question doesn't clearly reference any named entity, output an empty array: []
"""


def _extract_json_array(text: str) -> str:
    match = re.search(r"\[.*\]", text, re.DOTALL)
    return match.group(0) if match else "[]"


def link_entities(question: str) -> list[str]:
    response = _llm.invoke(
        [
            ("system", SYSTEM_PROMPT),
            ("user", question),
        ]
    )
    raw = _extract_json_array(response.content)
    try:
        names = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return [n.strip() for n in names if isinstance(n, str) and n.strip()]
