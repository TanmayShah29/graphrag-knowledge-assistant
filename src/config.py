"""Central config for the GraphRAG pipeline. Reads from environment / .env.

LLM layer is provider-agnostic (same pattern as ../multi-agent-code-review) —
every agent gets its model via src/llm.py's get_llm(), backed by LangChain's
init_chat_model. See README.md for the full provider table.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ── Neo4j ────────────────────────────────────────────────────────────────
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

if not NEO4J_PASSWORD:
    raise RuntimeError(
        "NEO4J_PASSWORD is not set. Copy .env.example to .env and fill in your "
        "Neo4j connection details (Neo4j Desktop or Aura free tier both work)."
    )

# ── LLM provider (same scheme as multi-agent-code-review) ────────────────
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "google_genai")
AGENT_MODEL = os.getenv("AGENT_MODEL", "gemini-2.5-flash")

_PROVIDER_KEY_ENV_VARS = {
    "anthropic": ["ANTHROPIC_API_KEY"],
    "openai": ["OPENAI_API_KEY"],
    "google_genai": ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
    "google_vertexai": ["GOOGLE_API_KEY"],
    "groq": ["GROQ_API_KEY"],
    "mistralai": ["MISTRAL_API_KEY"],
    "xai": ["XAI_API_KEY"],
    "fireworks": ["FIREWORKS_API_KEY"],
    "together": ["TOGETHER_API_KEY"],
    "cohere": ["COHERE_API_KEY"],
    "deepseek": ["DEEPSEEK_API_KEY"],
    "ollama": [],
    "bedrock": [],
}
_KEYLESS_PROVIDERS = {"ollama", "bedrock"}


def _resolve_api_key(provider: str):
    override = os.getenv("LLM_API_KEY")
    if override:
        return override
    for var in _PROVIDER_KEY_ENV_VARS.get(provider, []):
        value = os.getenv(var)
        if value:
            return value
    return None


LLM_API_KEY = _resolve_api_key(LLM_PROVIDER)

if LLM_PROVIDER not in _KEYLESS_PROVIDERS and not LLM_API_KEY:
    expected_vars = _PROVIDER_KEY_ENV_VARS.get(LLM_PROVIDER) or ["LLM_API_KEY"]
    raise RuntimeError(
        f"No API key found for LLM_PROVIDER={LLM_PROVIDER!r}. Set one of "
        f"{expected_vars} in your .env (or the universal LLM_API_KEY)."
    )

# ── Retrieval / ingestion tuning ──────────────────────────────────────────
MAX_HOPS = int(os.getenv("MAX_HOPS", "2"))
MAX_TRIPLES = int(os.getenv("MAX_TRIPLES", "40"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1500"))
