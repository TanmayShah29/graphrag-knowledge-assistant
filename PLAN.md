# Build Plan — GraphRAG (Knowledge Graph RAG)

Multi-hop, graph-grounded question answering: ingest documents into a Neo4j knowledge
graph via LLM-extracted entity/relationship triples, then answer questions by linking
entities in the question, traversing the graph N hops out, and synthesizing an answer
from the retrieved subgraph — instead of (or alongside) plain vector similarity search.

## Phase 0 — Environment & Scaffolding
- Python 3.10+, virtualenv, `requirements.txt` (neo4j driver, langchain core, python-dotenv,
  plus one LLM provider package — reusing the provider-agnostic pattern from
  `multi-agent-code-review`)
- Neo4j instance: easiest is Neo4j Desktop or Neo4j Aura free tier; `.env` needs
  `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD`, plus `LLM_PROVIDER`/`AGENT_MODEL`/API key
- Repo skeleton: `src/agents/`, `src/graph_db.py`, `src/state.py`, `src/ingest.py`,
  `src/retrieval.py`, `src/main.py`, `src/llm.py`

**Deliverable:** project boots, Neo4j connection succeeds (`python -m src.main check`).

## Phase 1 — Graph Schema & State Design
- Node label: `Entity {name, type}` (type is a free-text label like "Person", "Company",
  "Concept" — extracted, not a fixed enum, so any domain works)
- Relationship: generic `RELATES_TO {predicate, source_doc}` — the predicate string
  (e.g. "founded", "works at") carries the semantics; source_doc enables provenance
- Define `IngestState` (per-chunk: `text`, `triples`) and `QueryState` (`question`,
  `linked_entities`, `subgraph`, `answer`)

**Deliverable:** `state.py`, `graph_db.py` (thin Neo4j driver wrapper with `run_query`,
`upsert_triples`, `get_neighbors`).

## Phase 2 — Entity/Relationship Extractor Agent
- System prompt: raw text chunk → JSON list of `{subject, predicate, object, subject_type,
  object_type}` triples
- Single LLM call per chunk, structured JSON output (parsed + validated)
- Test in isolation against a few sample paragraphs — check triples are sensible, not
  hallucinated relationships between unrelated entities

**Deliverable:** `agents/extractor.py`, tested standalone.

## Phase 3 — Graph Loader
- Takes a list of triples → Cypher `MERGE` for each entity node and relationship
  (idempotent — re-ingesting the same doc doesn't create duplicates)
- Batch inserts for efficiency

**Deliverable:** `graph_db.py`'s `upsert_triples`, tested against a live Neo4j instance.

## Phase 4 — Ingestion Pipeline
- `src/ingest.py`: takes a text file or raw string → chunks it (simple paragraph/size-based
  chunking to start) → runs Extractor on each chunk → loads triples into Neo4j
- Track source doc name on each relationship for provenance

**Deliverable:** `python -m src.main ingest <file>` populates the graph.

## Phase 5 — Entity Linker (query time)
- System prompt: user's question → list of entity names/aliases mentioned or implied
- Fuzzy-match extracted names against existing graph nodes (case-insensitive, substring
  match to start) to find actual seed nodes to traverse from

**Deliverable:** `agents/entity_linker.py`, tested against sample questions.

## Phase 6 — Multi-Hop Graph Retriever
- Given seed entity names, run a Cypher traversal up to `MAX_HOPS` hops out, collecting
  every relationship/node encountered (variable-length path query)
- Cap total triples returned (avoid dumping the entire graph into context on a densely
  connected seed node)
- This is the core "multi-hop reasoning" piece — a single-hop lookup would just be
  ordinary graph lookup, not GraphRAG

**Deliverable:** `retrieval.py`'s `multi_hop_retrieve`, tested against a small seeded graph.

## Phase 7 — Answer Synthesizer
- System prompt: question + retrieved subgraph (as a list of `(subject) -[predicate]->
  (object)` facts) → grounded natural-language answer
- Must explicitly say when the graph doesn't contain enough information, rather than
  falling back to the model's own world knowledge unlabeled

**Deliverable:** `agents/synthesizer.py`, tested against retrieved subgraphs of varying
completeness.

## Phase 8 — CLI
- `python -m src.main ingest <file_or_text>` — runs the ingestion pipeline
- `python -m src.main query "<question>"` — runs entity linking → retrieval → synthesis,
  prints the linked entities, the retrieved subgraph, and the final answer
- `python -m src.main check` — verifies the Neo4j connection and LLM config

**Deliverable:** both commands work end-to-end.

## Phase 9 — Validation Pass
1. Ingest 2–3 short documents with overlapping entities (e.g. two articles mentioning the
   same company) — confirm the loader merges them into one node, not duplicates
2. Ask a single-hop question ("Who founded X?") — confirm direct retrieval works
3. Ask a genuine multi-hop question ("What products does the company founded by X's
   co-founder make?") — confirms multi-hop traversal is actually contributing, not just
   single-hop lookup dressed up
4. Ask something the graph has no information on — confirms the Synthesizer says so
   instead of hallucinating from general knowledge

## Phase 10 — Stretch Goals (post-MVP, priority order)
1. **Hybrid retrieval** — combine graph traversal with vector similarity search over chunk
   embeddings, for questions that don't cleanly map to graph entities
2. **Community detection & summarization** — cluster the graph (e.g. Louvain via Neo4j
   GDS) and pre-summarize each community, closer to the original Microsoft GraphRAG
   approach, for "give me an overview of X" style questions
3. **Graph visualization** — a small web view of the retrieved subgraph per query
4. **Incremental re-ingestion** — detect and update changed facts rather than only adding
5. **Run history persistence** — same JSONL-per-run pattern as `multi-agent-code-review`

## Status
- [x] Phase 0 — scaffolding
- [x] Phase 1 — graph schema + state design
- [x] Phase 2 — Extractor agent
- [x] Phase 3 — Graph loader
- [x] Phase 4 — Ingestion pipeline
- [x] Phase 5 — Entity Linker agent
- [x] Phase 6 — Multi-hop retriever
- [x] Phase 7 — Answer Synthesizer agent
- [x] Phase 8 — CLI
- [ ] Phase 9 — validation pass (needs a running Neo4j instance + API key — see README)
- [ ] Phase 10 — stretch goals
