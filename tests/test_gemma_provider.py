"""Transport tests: no Ollama download or network required."""
import importlib.util
import io
import json
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

import pytest

SRC = Path(__file__).resolve().parents[1] / "skills/adaptive-learn/runtime/gemma_provider.py"
spec = importlib.util.spec_from_file_location("gemma_provider", SRC)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


class FakeResponse:
    status = 200

    def __init__(self, body):
        self.body = io.BytesIO(body)

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size):
        return self.body.read(size)


def test_bounded_gemma_request():
    payload = {"message": {"content": "Əvvəlcə öz fikrini de."}, "model": "gemma4:12b",
               "eval_count": 12, "prompt_eval_count": 9}
    with patch.object(mod, "urlopen", return_value=FakeResponse(json.dumps(payload).encode())) as fn:
        result = mod.OllamaGemmaProvider().generate(system="Socratic guide", prompt="Birinci sual")
    sent = json.loads(fn.call_args.args[0].data)
    assert sent["stream"] is False
    assert sent["messages"][1]["content"] == "Birinci sual"
    assert sent["options"]["num_predict"] == 450
    assert result.output_tokens == 12


@pytest.mark.parametrize("url", ["https://evil.com:443", "http://169.254.169.254:80",
                                  "http://user:pass@localhost:11434",
                                  "http://localhost:11434/evil", "http://127.0.0.1", "file:///tmp/gemma"])
def test_invalid_endpoints(url):
    with pytest.raises(ValueError):
        mod.GemmaConfig(base_url=url)


def test_input_cap():
    with patch.object(mod, "urlopen") as fn:
        with pytest.raises(ValueError):
            mod.OllamaGemmaProvider().generate(system="s", prompt="x" * 12_000)
        fn.assert_not_called()


def test_empty_output_fails_closed():
    with patch.object(mod, "urlopen", return_value=FakeResponse(b'{"message":{"content":""},"model":"gemma4:12b"}')):
        with pytest.raises(mod.GemmaProviderError, match="local_model_invalid_response"):
            mod.OllamaGemmaProvider().generate(system="s", prompt="q")


def test_connection_errors_are_sanitized():
    with patch.object(mod, "urlopen", side_effect=URLError("confidential host")):
        with pytest.raises(mod.GemmaProviderError, match="^local_model_unavailable$"):
            mod.OllamaGemmaProvider().generate(system="s", prompt="q")
