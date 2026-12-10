"""Any OpenAI-compatible provider: LLM_API_KEY / LLM_BASE_URL / LLM_MODEL, falling back to TritonAI."""
import pytest

from mccr import llm


def test_model_override(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "my-model")
    assert llm.env_overrides({"model": "api-glm-5.3-flash", "temperature": 0})["model"] == "my-model"
    monkeypatch.delenv("LLM_MODEL")
    assert llm.env_overrides({"model": "api-glm-5.3-flash"})["model"] == "api-glm-5.3-flash"


def test_key_and_url(monkeypatch):
    monkeypatch.delenv("TRITONAI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        llm._api_key()
    monkeypatch.setenv("TRITONAI_API_KEY", "t")
    assert llm._api_key() == "t"
    monkeypatch.setenv("LLM_API_KEY", "k")
    assert llm._api_key() == "k"
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:8000/v1")
    c = llm.TritonAIClient("m")
    assert str(c.client.base_url).startswith("http://localhost:8000/v1")
    monkeypatch.delenv("LLM_BASE_URL")
    assert str(llm.TritonAIClient("m").client.base_url).startswith(llm.BASE_URL)
