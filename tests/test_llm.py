#!/usr/bin/env python3
"""Unit tests for OpenAI-compatible local LLM client (chat_template_kwargs & JSON extraction)."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))
from traceproof import llm  # noqa: E402


class _FakeHTTPResponse:
    def __init__(self, body: dict) -> None:
        self._bytes = json.dumps(body).encode("utf-8")

    def read(self) -> bytes:
        return self._bytes

    def __enter__(self) -> "_FakeHTTPResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestLocalLLMClient(unittest.TestCase):
    def test_call_local_llm_sends_optional_chat_template_kwargs(self) -> None:
        captured: list[dict] = []

        def fake_urlopen(req, timeout=300):
            captured.append(json.loads(req.data.decode("utf-8")))
            return _FakeHTTPResponse(
                {
                    "choices": [
                        {
                            "message": {"content": '{"study_scope": "out_of_scope", "facts": []}'},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": 120, "completion_tokens": 15},
                }
            )

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            parsed1, meta1 = llm.call_local_llm(
                "http://127.0.0.1:8080/v1",
                "model-a",
                "sys",
                "usr",
            )
            parsed2, meta2 = llm.call_local_llm(
                "http://127.0.0.1:8080/v1",
                "model-harmony",
                "sys",
                "usr",
                api_key="test-key",
                chat_template_kwargs={"reasoning_effort": "low"},
            )

        self.assertEqual(parsed1["study_scope"], "out_of_scope")
        self.assertEqual(parsed2["facts"], [])
        self.assertEqual(meta1["prompt_tokens"], 120)
        self.assertEqual(meta2["finish_reason"], "stop")

        # Without chat_template_kwargs: key omitted for full backward compatibility
        self.assertNotIn("chat_template_kwargs", captured[0])
        self.assertTrue(captured[0]["cache_prompt"])
        self.assertEqual(captured[0]["response_format"], {"type": "json_object"})

        # With chat_template_kwargs: forwarded verbatim
        self.assertEqual(captured[1]["chat_template_kwargs"], {"reasoning_effort": "low"})

    def test_call_local_llm_rejects_non_dict_chat_template_kwargs(self) -> None:
        with self.assertRaises(ValueError):
            llm.call_local_llm(
                "http://127.0.0.1:8080/v1",
                "model-harmony",
                "sys",
                "usr",
                chat_template_kwargs=["invalid"],  # type: ignore[arg-type]
            )

    def test_extract_json_payload_strips_think_and_code_fences(self) -> None:
        raw = '<think>internal reasoning</think>\n```json\n{"study_scope":"toxicity_or_health","facts":[]}\n```'
        parsed = llm._extract_json_payload(raw)
        self.assertEqual(parsed, {"study_scope": "toxicity_or_health", "facts": []})


if __name__ == "__main__":
    unittest.main(verbosity=2)
