"""Thin Neo4j driver wrapper: connection management, idempotent triple upserts,
and the Cypher queries used by ingestion and retrieval.

Graph schema (deliberately simple and domain-agnostic):
  (:Entity {name, type})-[:RELATES_TO {predicate, source_doc}]->(:Entity {name, type})

`name` is treated as the natural key for MERGE — re-ingesting the same entity
name (case-sensitive) reuses the existing node rather than duplicating it.
"""
from typing import List
from neo4j import GraphDatabase
from src.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, MAX_TRIPLES
from src.state import Triple

_driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def close():
    _driver.close()


def check_connection() -> bool:
    with _driver.session() as session:
        session.run("RETURN 1").single()
    return True


def ensure_constraints():
    """Unique constraint on Entity.name so MERGE behaves as a real upsert."""
    with _driver.session() as session:
        session.run(
            "CREATE CONSTRAINT entity_name_unique IF NOT EXISTS "
            "FOR (e:Entity) REQUIRE e.name IS UNIQUE"
        )


def upsert_triples(triples: List[Triple]) -> int:
    """MERGE each triple's two entity nodes and the relationship between them.
    Idempotent: re-running with the same triples doesn't create duplicates.
    Returns the number of triples written.
    """
    if not triples:
        return 0

    query = """
    UNWIND $rows AS row
    MERGE (s:Entity {name: row.subject})
      ON CREATE SET s.type = row.subject_type
    MERGE (o:Entity {name: row.object})
      ON CREATE SET o.type = row.object_type
    MERGE (s)-[r:RELATES_TO {predicate: row.predicate}]->(o)
      ON CREATE SET r.source_doc = row.source_doc
    """
    rows = [
        {
            "subject": t.subject,
            "subject_type": t.subject_type,
            "object": t.object,
            "object_type": t.object_type,
            "predicate": t.predicate,
            "source_doc": t.source_doc,
        }
        for t in triples
    ]
    with _driver.session() as session:
        session.run(query, rows=rows)
    return len(triples)


def find_entities_like(names: List[str]) -> List[str]:
    """Fuzzy-match candidate entity names (from the Entity Linker agent)
    against actual node names in the graph, case-insensitive substring match
    in both directions. Returns the real graph node names to use as seeds.
    """
    if not names:
        return []

    query = """
    UNWIND $candidates AS candidate
    MATCH (e:Entity)
    WHERE toLower(e.name) CONTAINS toLower(candidate)
       OR toLower(candidate) CONTAINS toLower(e.name)
    RETURN DISTINCT e.name AS name
    """
    with _driver.session() as session:
        result = session.run(query, candidates=names)
        return [record["name"] for record in result]


def multi_hop_neighbors(seed_names: List[str], max_hops: int) -> List[Triple]:
    """Variable-length path traversal out from the seed entities, up to
    max_hops relationships away. This is the core "multi-hop reasoning" step:
    a single-hop lookup only sees direct neighbors, this sees chains of
    connections between them.
    """
    if not seed_names:
        return []

    query = f"""
    MATCH (seed:Entity)
    WHERE seed.name IN $seed_names
    MATCH path = (seed)-[:RELATES_TO*1..{max_hops}]-(neighbor:Entity)
    UNWIND relationships(path) AS rel
    WITH DISTINCT rel, startNode(rel) AS s, endNode(rel) AS o
    RETURN s.name AS subject, s.type AS subject_type,
           rel.predicate AS predicate,
           o.name AS object, o.type AS object_type,
           rel.source_doc AS source_doc
    LIMIT $limit
    """
    with _driver.session() as session:
        result = session.run(query, seed_names=seed_names, limit=MAX_TRIPLES)
        return [
            Triple(
                subject=r["subject"],
                subject_type=r["subject_type"] or "Unknown",
                predicate=r["predicate"],
                object=r["object"],
                object_type=r["object_type"] or "Unknown",
                source_doc=r["source_doc"] or "",
            )
            for r in result
        ]


def graph_stats() -> dict:
    query = """
    MATCH (e:Entity) WITH count(e) AS node_count
    MATCH ()-[r:RELATES_TO]->() RETURN node_count, count(r) AS rel_count
    """
    with _driver.session() as session:
        record = session.run(query).single()
        if record is None:
            return {"node_count": 0, "rel_count": 0}
        return {"node_count": record["node_count"], "rel_count": record["rel_count"]}
