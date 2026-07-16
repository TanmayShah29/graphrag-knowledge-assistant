# CLAUDE.md

Guidance for Claude (via Claude Code or any agentic session) working in this repo.

## What this project is

GraphRAG: documents are ingested into a Neo4j knowledge graph as LLM-extracted
`(subject, predicate, object)` triples; questions are answered by linking entities in
the question, traversing the graph multiple hops out via Cypher, and synthesizing an
answer from the retrieved subgraph. See `README.md` for the architecture diagram and
`PLAN.md` for the full build plan and phase status.

**It's provider-agnostic**, same pattern as the sibling project
`../multi-agent-code-review`: every agent calls `src/llm.py`'s `get_llm()` instead of
importing a provider SDK directly.

## Project structure

```
src/
  config.py         # env/config: Neo4j connection, LLM_PROVIDER/AGENT_MODEL/API key, MAX_HOPS, MAX_TRIPLES, CHUNK_SIZE
  llm.py             # get_llm(temperature) — same factory pattern as multi-agent-code-review
  state.py            # Triple, IngestResult, QueryResult dataclasses
  graph_db.py          # Neo4j driver wrapper: upsert_triples, find_entities_like, multi_hop_neighbors
  ingest.py              # chunking + ingestion pipeline
  retrieval.py            # entity linking -> multi-hop retrieval pipeline
  main.py                   # CLI: check / ingest / query
  agents/
    extractor.py            # text chunk -> triples (ingestion time)
    entity_linker.py          # question -> candidate entity names (query time)
    synthesizer.py              # question + subgraph -> grounded answer (query time)
samples/
  ai_companies.txt   # ready-to-ingest sample doc with genuine multi-hop chains
```

## Core invariants — do not break these

- **No agent file imports a provider SDK directly** — only `from src.llm import
  get_llm`. Same rule as `multi-agent-code-review`; keep provider logic confined to
  `src/llm.py` and `src/config.py`.
- **Entity names must be canonical and consistent within a single ingestion pass.**
  The graph's ability to merge references to "the same thing" depends entirely on the
  Extractor producing the same string for the same entity. If you touch
  `extractor.py`'s prompt, keep the canonicalization instruction — dropping it silently
  fragments the graph into duplicate nodes.
- **`graph_db.py`'s `upsert_triples` must stay idempotent (MERGE, not CREATE).**
  Re-ingesting the same document should never duplicate nodes/relationships. If you add
  a new Cypher write query anywhere, use `MERGE` with a natural key, not `CREATE`.
- **The Synthesizer must only use the retrieved subgraph, never fall back to general
  world knowledge silently.** This is what makes answers checkable against the graph.
  If you touch its prompt, keep the explicit "not enough information" instruction.
- **Multi-hop traversal (`multi_hop_neighbors`) never calls an LLM.** It's a plain
  Cypher variable-length path query — keep retrieval fast/deterministic and keep
  "reasoning" (interpreting the question, synthesizing the answer) in the LLM agents,
  not mixed into the graph query itself.
- **`MAX_TRIPLES` must always cap `multi_hop_neighbors`'s Cypher `LIMIT`.** Without it,
  a densely connected seed entity can return a huge subgraph and blow out the
  Synthesizer's context. Any new retrieval query needs the same cap.

## Conventions

- Extractor temperature is `0.1` (extraction should be close to deterministic), Entity
  Linker is `0.0`, Synthesizer is `0.2` (a little more room for well-written prose).
- Relationship type in Neo4j is always the generic `RELATES_TO`, with the actual
  semantics carried in the `predicate` property string. Don't create per-predicate
  relationship types (e.g. `:FOUNDED`) — that would require a fixed predicate vocabulary,
  which defeats the point of LLM-driven, domain-agnostic extraction.
- `source_doc` is stored on relationships (not nodes) for provenance, since the same
  entity can appear across many documents but a given fact came from one place.

## When adding a new agent or pipeline step

1. Add any new fields it needs to the relevant dataclass in `state.py`.
2. Write the function to take and return plain data (a dataclass or list of them) —
   there's no LangGraph state machine here (see `state.py`'s docstring for why), so
   don't introduce one unless a step actually needs a retry loop.
3. Wire it into `ingest.py` or `retrieval.py`'s pipeline function, and expose it via a
   new `main.py` subcommand if it's user-facing.
4. Update the architecture diagram in `README.md` and the phase/status notes in
   `PLAN.md`.

## Testing changes

No automated test suite yet (Phase 9 in `PLAN.md` is a manual validation pass — judging
whether extracted triples and synthesized answers are actually correct needs a human).
Until an eval harness exists, validate changes with:

```bash
python -m src.main check
python -m src.main ingest samples/ai_companies.txt
python -m src.main query "What does the company founded by the person who used to work at OpenAI before starting Anthropic make?"
```

The multi-hop question above is the important one to re-check after any change to
`extractor.py`, `graph_db.py`, or `retrieval.py` — it only answers correctly if
canonicalization, upsert, and traversal are all still working together correctly.

## Things NOT to do

- Don't let the Extractor or Synthesizer write directly to Neo4j — all writes go
  through `graph_db.py`'s `upsert_triples`, so there's one place that enforces the
  idempotent-MERGE invariant.
- Don't let the Synthesizer see raw Cypher or graph internals — it only ever gets
  plain-language fact strings (`Triple.as_fact_string()`), so its prompt stays portable
  across any graph schema changes.
- Don't hardcode a provider name or model name anywhere outside `src/config.py` and
  `src/llm.py`, same rule as `multi-agent-code-review`.
