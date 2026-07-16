"""Synthesizer Agent — turns a retrieved subgraph (a list of facts) plus the
original question into a grounded natural-language answer. Must explicitly
flag when the graph doesn't have enough information rather than silently
falling back to the model's own world knowledge.
"""
from src.llm import get_llm
from src.state import Triple

_llm = get_llm(temperature=0.2)

SYSTEM_PROMPT = """You are answering a question using ONLY the facts retrieved from a \
knowledge graph, listed below as (subject) -[predicate]-> (object) triples.

Rules:
- Base your answer only on the given facts. Do not add information from your own
  general knowledge, even if you're confident it's true.
- If the facts are enough to answer, give a direct, well-written answer and briefly
  mention which facts (in plain language, not the raw triple syntax) support it.
- If the facts are NOT enough to answer the question, say so explicitly — start your
  answer with "The knowledge graph doesn't contain enough information to answer this"
  and explain what's missing. Do not guess.
"""


def synthesize_answer(question: str, subgraph: list[Triple]) -> str:
    if not subgraph:
        facts_block = "(no facts retrieved)"
    else:
        facts_block = "\n".join(t.as_fact_string() for t in subgraph)

    response = _llm.invoke(
        [
            ("system", SYSTEM_PROMPT),
            ("user", f"Question: {question}\n\nRetrieved facts:\n{facts_block}"),
        ]
    )
    return response.content
