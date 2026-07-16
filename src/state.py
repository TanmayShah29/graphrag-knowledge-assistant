"""Shared data structures for the ingestion and query pipelines.

These are plain dataclasses rather than a LangGraph AgentState — the two
pipelines (ingest, query) are simpler linear sequences, not a retry loop, so
a full state machine is more machinery than the problem needs. See
../multi-agent-code-review for an example of when a retry loop *does*
warrant a graph.
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Triple:
    """One (subject) -[predicate]-> (object) fact extracted from a document."""
    subject: str
    subject_type: str
    predicate: str
    object: str
    object_type: str
    source_doc: str = ""

    def as_fact_string(self) -> str:
        return f"({self.subject}) -[{self.predicate}]-> ({self.object})"


@dataclass
class IngestResult:
    source_doc: str
    chunks_processed: int = 0
    triples_extracted: List[Triple] = field(default_factory=list)
    triples_loaded: int = 0
    errors: List[str] = field(default_factory=list)


@dataclass
class QueryResult:
    question: str
    linked_entities: List[str] = field(default_factory=list)
    subgraph: List[Triple] = field(default_factory=list)
    answer: str = ""
    grounded: bool = True  # False if the Synthesizer had to say "not in the graph"
