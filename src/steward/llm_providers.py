from __future__ import annotations
from typing import Any, Dict
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential_jitter

class LLMBase:
    def plan(self, system: str, user: str) -> str:
        raise NotImplementedError

class OpenRouterLLM(LLMBase):
    def __init__(self, model: str, api_key: str):
        self.model = model
        self.client = httpx.Client(base_url="https://openrouter.ai/api/v1", headers={
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "https://local.tool",
            "X-Title": "BacklogSteward"
        }, timeout=60.0)
    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,3))
    def plan(self, system: str, user: str) -> str:
        r = self.client.post("/chat/completions", json={
            "model": self.model,
            "messages": [{"role":"system","content": system}, {"role":"user","content": user}],
            "temperature": 0.2
        })
        r.raise_for_status()
        js = r.json()
        return js["choices"][0]["message"]["content"]

class OllamaLLM(LLMBase):
    def __init__(self, model: str, base_url: str):
        self.model = model
        self.client = httpx.Client(base_url=base_url.rstrip("/"), timeout=60.0)
    @retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,3))
    def plan(self, system: str, user: str) -> str:
        r = self.client.post("/api/chat", json={
            "model": self.model,
            "messages": [{"role":"system","content": system}, {"role":"user","content": user}],
            "stream": False
        })
        r.raise_for_status()
        js = r.json()
        return js.get("message",{}).get("content","")
