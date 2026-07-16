"""CLI entrypoint.

Usage:
    python -m src.main check
    python -m src.main ingest path/to/document.txt
    python -m src.main query "Who founded the company that makes X?"
"""
import sys
from src.graph_db import check_connection, graph_stats, close
from src.ingest import ingest_file
from src.retrieval import retrieve
from src.agents.synthesizer import synthesize_answer


def cmd_check():
    print("Checking Neo4j connection...")
    check_connection()
    stats = graph_stats()
    print(f"Connected. Graph currently has {stats['node_count']} entities "
          f"and {stats['rel_count']} relationships.")


def cmd_ingest(path: str):
    print(f"Ingesting {path} ...")
    result = ingest_file(path)
    print(f"Processed {result.chunks_processed} chunk(s), "
          f"extracted {len(result.triples_extracted)} triple(s), "
          f"loaded {result.triples_loaded} into the graph.")
    if result.errors:
        print("Errors:")
        for err in result.errors:
            print(f"  - {err}")
    stats = graph_stats()
    print(f"Graph now has {stats['node_count']} entities, {stats['rel_count']} relationships.")


def cmd_query(question: str):
    result = retrieve(question)

    print("=" * 70)
    print("LINKED ENTITIES")
    print("=" * 70)
    print(", ".join(result.linked_entities) or "(none found)")

    print("\n" + "=" * 70)
    print(f"RETRIEVED SUBGRAPH ({len(result.subgraph)} facts)")
    print("=" * 70)
    for triple in result.subgraph:
        print(f"  {triple.as_fact_string()}")
    if not result.subgraph:
        print("  (none)")

    answer = synthesize_answer(question, result.subgraph)

    print("\n" + "=" * 70)
    print("ANSWER")
    print("=" * 70)
    print(answer)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    command = sys.argv[1]

    try:
        if command == "check":
            cmd_check()
        elif command == "ingest" and len(sys.argv) >= 3:
            cmd_ingest(sys.argv[2])
        elif command == "query" and len(sys.argv) >= 3:
            cmd_query(" ".join(sys.argv[2:]))
        else:
            print(__doc__)
            sys.exit(1)
    finally:
        close()


if __name__ == "__main__":
    main()
