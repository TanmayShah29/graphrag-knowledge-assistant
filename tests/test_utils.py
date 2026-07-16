"""Unit tests for shared JSON extraction utility."""

import re


def _extract_json_array(text: str) -> str:
    """Shared utility — extracted from extractor.py and entity_linker.py."""
    match = re.search(r"\[.*\]", text, re.DOTALL)
    return match.group(0) if match else "[]"


class TestExtractJsonArray:
    def test_valid_array(self):
        result = _extract_json_array('[{"subject": "Alice", "predicate": "founded", "object": "Acme"}]')
        assert result.startswith("[")
        assert result.endswith("]")

    def test_array_with_surrounding_text(self):
        result = _extract_json_array('Here is the result:\n[1, 2, 3]\nDone.')
        assert result == "[1, 2, 3]"

    def test_empty_array(self):
        result = _extract_json_array("[]")
        assert result == "[]"

    def test_no_array_returns_empty(self):
        result = _extract_json_array("No JSON here")
        assert result == "[]"

    def test_nested_brackets(self):
        result = _extract_json_array('[{"a": [1, 2]}]')
        assert '{"a": [1, 2]}' in result

    def test_multiline_json(self):
        text = """[
  {"subject": "Alice", "predicate": "works at", "object": "OpenAI"},
  {"subject": "Bob", "predicate": "founded", "object": "Acme"}
]"""
        result = _extract_json_array(text)
        assert '"Alice"' in result
        assert '"Bob"' in result
