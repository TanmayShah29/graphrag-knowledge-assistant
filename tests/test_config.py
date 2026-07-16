"""Unit tests for src.config — configuration loading."""

import os
from unittest.mock import patch

from src import config as cfg


class TestConfig:
    def test_neo4j_settings(self):
        assert cfg.NEO4J_URI is not None
        assert cfg.NEO4J_USER is not None

    def test_llm_settings(self):
        assert cfg.LLM_PROVIDER is not None
        assert cfg.AGENT_MODEL is not None

    def test_retrieval_settings(self):
        assert cfg.MAX_HOPS >= 1
        assert cfg.MAX_TRIPLES > 0
        assert cfg.CHUNK_SIZE > 0
