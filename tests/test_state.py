"""Unit tests for src.state — dataclasses."""

from src.state import Triple, IngestResult, QueryResult


class TestTriple:
    def test_creation(self):
        t = Triple(
            subject="Alice",
            subject_type="Person",
            predicate="founded",
            object="Acme",
            object_type="Company",
            source_doc="test.txt",
        )
        assert t.subject == "Alice"
        assert t.predicate == "founded"

    def test_as_fact_string(self):
        t = Triple(
            subject="Alice",
            subject_type="Person",
            predicate="founded",
            object="Acme",
            object_type="Company",
            source_doc="test.txt",
        )
        fact = t.as_fact_string()
        assert "Alice" in fact
        assert "founded" in fact
        assert "Acme" in fact

    def test_citation(self):
        t = Triple(
            subject="Alice",
            subject_type="Person",
            predicate="founded",
            object="Acme",
            object_type="Company",
            source_doc="test.txt",
        )
        assert t.source_doc == "test.txt"


class TestIngestResult:
    def test_creation(self):
        result = IngestResult(source_doc="test.txt", triples_loaded=5, chunks_processed=2, errors=[])
        assert result.triples_loaded == 5
        assert result.errors == []

    def test_with_errors(self):
        result = IngestResult(source_doc="test.txt", triples_loaded=2, errors=["bad chunk"])
        assert len(result.errors) == 1


class TestQueryResult:
    def test_creation(self):
        result = QueryResult(question="What?")
        assert result.question == "What?"
        assert result.grounded is True
        assert result.answer == ""

    def test_with_answer(self):
        result = QueryResult(
            question="Who founded Acme?",
            linked_entities=["Acme"],
            answer="Alice founded Acme.",
            grounded=True,
        )
        assert result.grounded is True
        assert len(result.linked_entities) == 1
