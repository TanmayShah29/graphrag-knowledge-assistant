# GraphRAG (Knowledge Graph RAG)

Multi-hop, graph-grounded question answering. Documents are ingested into a Neo4j
knowledge graph as LLM-extracted entity/relationship triples; questions are answered by
linking entities in the question, traversing the graph multiple hops out, and
synthesizing an answer from the retrieved subgraph — instead of (or alongside) plain
vector similarity search.

**Works with any AI API.** Same provider-agnostic `src/llm.py` pattern as
[`../multi-agent-code-review`](../multi-agent-code-review) — swap providers via `.env`.

## Why graph retrieval instead of just vector search?

Plain RAG retrieves chunks that are *textually similar* to the question. That works
well when the answer lives in one chunk, but breaks down on questions that require
connecting facts stated in different documents — "what does the company founded by the
person who used to work at X make?" requires chaining three separate facts together.
Graph retrieval instead asks: which entities does the question touch, and what's
connected to them, N hops out? That's a fundamentally different retrieval shape, and
it's what makes multi-hop questions answerable at all.

## Architecture

```
INGESTION:
  document text ─▶ chunk ─▶ Extractor Agent ─▶ triples ─▶ Neo4j (MERGE, idempotent)

QUERY:
  question ─▶ Entity Linker Agent ─▶ candidate names
            ─▶ fuzzy-match against graph ─▶ seed entities
            ─▶ multi-hop Cypher traversal (up to MAX_HOPS) ─▶ subgraph
            ─▶ Synthesizer Agent ─▶ grounded answer
```

Graph schema (deliberately simple, domain-agnostic):
```
(:Entity {name, type})-[:RELATES_TO {predicate, source_doc}]->(:Entity {name, type})
```

## Agents

- **Extractor** — text chunk → JSON list of `{subject, predicate, object}` triples with
  type labels, used during ingestion.
- **Entity Linker** — question → candidate entity names, fuzzy-matched against real
  graph nodes to find traversal seed points.
- **Synthesizer** — question + retrieved subgraph (as plain-language facts) → grounded
  answer. Explicitly says when the graph doesn't have enough information, rather than
  quietly filling gaps from the model's own world knowledge.

The multi-hop traversal itself (`src/graph_db.py`'s `multi_hop_neighbors`) is a plain
Cypher variable-length path query — no LLM involved, which keeps retrieval fast and
deterministic.

## Setup

**1. Get a Neo4j instance.** Either:
- [Neo4j Desktop](https://neo4j.com/download/) (local, free), or
- [Neo4j Aura Free](https://neo4j.com/cloud/aura-free/) (hosted, free tier, no local install)

**2. Install dependencies and configure:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # fill in NEO4J_* and your LLM provider/key
python -m src.main check   # verify both Neo4j and the LLM config are working
```

## Run

```bash
# Ingest a document (there's a sample one ready to try)
python -m src.main ingest samples/ai_companies.txt

# Ask a single-hop question
python -m src.main query "Who founded Anthropic?"

# Ask a genuine multi-hop question — this is the one that proves graph
# retrieval is doing real work, not just single-hop lookup in disguise
python -m src.main query "What does the company founded by the person who used to work at OpenAI before starting Anthropic make?"

# Ask something the graph has no info on — Synthesizer should say so, not guess
python -m src.main query "What is the capital of France?"
```

## Bring your own AI API

Identical scheme to `multi-agent-code-review` — see that project's README for the full
provider table (Anthropic, OpenAI, Gemini, Groq, Mistral, xAI, Ollama, etc.). Set
`LLM_PROVIDER`, `AGENT_MODEL`, and the matching API key in `.env`.

## Tuning

- `MAX_HOPS` (default 2) — how far to traverse from seed entities. Higher = more
  multi-hop reach, but more noise and slower/larger context for the Synthesizer.
- `MAX_TRIPLES` (default 40) — hard cap on facts returned per query, so a densely
  connected seed entity doesn't dump the whole graph into context.
- `CHUNK_SIZE` (default 1500 chars) — how documents are split before extraction.

## Roadmap

- [x] Neo4j graph schema + idempotent triple upsert
- [x] Extractor, Entity Linker, and Synthesizer agents
- [x] Multi-hop Cypher traversal
- [x] CLI (`check` / `ingest` / `query`)
- [x] Sample document for immediate testing
- [ ] Hybrid retrieval — combine graph traversal with vector similarity search over chunks
- [ ] Community detection & summarization (closer to the original Microsoft GraphRAG
      approach) for "give me an overview of X" style questions
- [ ] Graph visualization of the retrieved subgraph per query
- [ ] Incremental re-ingestion (update changed facts, not just add new ones)
- [ ] Run history persistence (same JSONL-per-run pattern as `multi-agent-code-review`)
