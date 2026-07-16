"""Extractor Agent — turns a raw text chunk into a list of (subject, predicate,
object) triples for loading into the knowledge graph.
"""
import json
import re
from src.llm import get_llm
from src.state import Triple

_llm = get_llm(temperature=0.1)

SYSTEM_PROMPT = """You are an information extraction system. Read the given text and \
extract factual relationships between named entities (people, organizations, places, \
products, concepts — whatever the text actually discusses).

Output ONLY a JSON array, nothing else, where each element is:
{
  "subject": "<entity name, canonical form>",
  "subject_type": "<short type label, e.g. Person, Company, Product, Concept>",
  "predicate": "<short verb phrase, e.g. \\"founded\\", \\"works at\\", \\"acquired\\">",
  "object": "<entity name, canonical form>",
  "object_type": "<short type label>"
}

Rules:
- Use canonical, consistent names for the same entity across triples (e.g. always
  "Marie Curie", not sometimes "Curie" and sometimes "Marie Curie") so the graph
  merges references to the same entity into one node.
- Only extract relationships the text actually states or clearly implies — do not
  invent facts from general world knowledge.
- Keep predicates short and consistent (prefer "founded" over "was the founder of").
- If the text contains no clear factual relationships, output an empty array: []
"""


def _extract_json_array(text: str) -> str:
    match = re.search(r"\[.*\]", text, re.DOTALL)
    return match.group(0) if match else "[]"


def extract_triples(chunk_text: str, source_doc: str) -> list[Triple]:
    response = _llm.invoke(
        [
            ("system", SYSTEM_PROMPT),
            ("user", f"Text:\n{chunk_text}"),
        ]
    )
    raw = _extract_json_array(response.content)

    try:
        rows = json.loads(raw)
    except json.JSONDecodeError:
        return []

    triples = []
    for row in rows:
        try:
            triples.append(
                Triple(
                    subject=row["subject"].strip(),
                    subject_type=row.get("subject_type", "Unknown").strip(),
                    predicate=row["predicate"].strip(),
                    object=row["object"].strip(),
                    object_type=row.get("object_type", "Unknown").strip(),
                    source_doc=source_doc,
                )
            )
        except (KeyError, AttributeError):
            continue  # skip malformed rows rather than failing the whole batch

    return triples
