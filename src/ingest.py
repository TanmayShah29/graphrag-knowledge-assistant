"""Ingestion pipeline: raw document text -> chunks -> extracted triples -> Neo4j.
"""
import os
from src.config import CHUNK_SIZE
from src.state import IngestResult
from src.agents.extractor import extract_triples
from src.graph_db import upsert_triples, ensure_constraints


def _chunk_text(text: str, chunk_size: int) -> list[str]:
    """Simple paragraph-aware chunking: accumulate paragraphs until adding the
    next one would exceed chunk_size, so entities aren't split mid-sentence as
    often as a naive character-count split would cause.
    """
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks, current = [], ""

    for para in paragraphs:
        if current and len(current) + len(para) > chunk_size:
            chunks.append(current)
            current = para
        else:
            current = f"{current}\n\n{para}" if current else para

    if current:
        chunks.append(current)

    return chunks or [text]


def ingest_text(text: str, source_doc: str) -> IngestResult:
    ensure_constraints()
    result = IngestResult(source_doc=source_doc)

    chunks = _chunk_text(text, CHUNK_SIZE)
    for chunk in chunks:
        try:
            triples = extract_triples(chunk, source_doc)
            result.triples_extracted.extend(triples)
            result.triples_loaded += upsert_triples(triples)
            result.chunks_processed += 1
        except Exception as e:  # keep going on a single bad chunk
            result.errors.append(f"Chunk failed: {e}")

    return result


def ingest_file(path: str) -> IngestResult:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return ingest_text(text, source_doc=os.path.basename(path))
