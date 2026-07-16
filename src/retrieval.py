"""Query-time retrieval pipeline: question -> linked entities -> multi-hop
subgraph. This is the piece that makes it "GraphRAG" rather than plain graph
lookup — retrieval follows chains of relationships out from the seed
entities, not just their direct neighbors.
"""
from src.config import MAX_HOPS
from src.state import QueryResult
from src.agents.entity_linker import link_entities
from src.graph_db import find_entities_like, multi_hop_neighbors


def retrieve(question: str) -> QueryResult:
    result = QueryResult(question=question)

    candidate_names = link_entities(question)
    seed_names = find_entities_like(candidate_names)
    result.linked_entities = seed_names

    if not seed_names:
        return result  # nothing to traverse from; synthesizer will say so

    result.subgraph = multi_hop_neighbors(seed_names, max_hops=MAX_HOPS)
    return result
