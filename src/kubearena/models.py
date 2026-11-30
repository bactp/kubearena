"""Model backends. Lightweight on purpose: the research target is the agent."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol


class ModelError(Exception):
    """The model endpoint failed. Not attributable to the model's behaviour."""


class ModelOutputError(ModelError):
    """The endpoint could not parse what the model generated (gpt-oss on vLLM answers 500 "unexpected tokens remaining
    in message header" when the model writes an invalid tool header such as `to=patch?`). Attributable to the model:
    the agent treats it as a malformed reply. Not retried: at temperature 0 the same output comes back."""

    HARMONY = "unexpected tokens remaining in message header"


@dataclass
class Reply:
    text: str
    tokens_in: int | None = None
    tokens_out: int | None = None
    latency_s: float = 0.0


class ChatModel(Protocol):
    def describe(self) -> dict: ...
    def generate(self, messages: list[dict]) -> Reply: ...


class OpenAICompatModel:
    """Any OpenAI-compatible /chat/completions endpoint (vLLM, Ollama, frontier APIs)."""

    def __init__(self, model: str, base_url: str, api_key_env: str | None = None,
                 temperature: float = 0.0, max_tokens: int = 1024, seed: int | None = None,
                 timeout_s: int = 120, retries: int = 2, max_tokens_param: str = "max_tokens",
                 extra_body: dict | None = None):
        self.model, self.base_url = model, base_url.rstrip("/")
        self.api_key_env = api_key_env
        # temperature=None omits it (some models accept only their default); max_tokens_param is "max_completion_tokens"
        # for the OpenAI reasoning models, which reject "max_tokens"
        self.params = {max_tokens_param: max_tokens}
        if temperature is not None:
            self.params["temperature"] = temperature
        if seed is not None:
            self.params["seed"] = seed
        # extra request fields, e.g. {"chat_template_kwargs": {"enable_thinking": false}} for Qwen3 on vLLM
        self.params.update(extra_body or {})
        self.timeout_s, self.retries = timeout_s, retries
        self.served_id: str | None = None

    def describe(self) -> dict:
        return {"provider": "openai-compatible", "id": self.model, "served_id": self.served_id,
                "endpoint": self.base_url, "params": dict(self.params), "weights_ref": None}

    def generate(self, messages: list[dict]) -> Reply:
        return self.chat(messages)[0]

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> tuple[Reply, dict]:
        """-> (reply, the assistant message as returned, with any tool_calls)."""
        req_body = {"model": self.model, "messages": messages, **self.params}
        if tools:
            req_body["tools"] = tools
        body = json.dumps(req_body).encode()
        headers = {"Content-Type": "application/json"}
        if self.api_key_env:
            key = os.environ.get(self.api_key_env)
            if not key:
                raise ModelError(f"environment variable {self.api_key_env} is not set")
            headers["Authorization"] = f"Bearer {key}"
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            t0 = time.monotonic()
            try:
                req = urllib.request.Request(f"{self.base_url}/chat/completions", body, headers)
                with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                    data = json.load(r)
                self.served_id = data.get("model", self.served_id)
                usage = data.get("usage") or {}
                msg = data["choices"][0]["message"]
                return (Reply(msg.get("content") or "",   # gpt-oss on vLLM omits "content" when it ends in reasoning only
                              usage.get("prompt_tokens"), usage.get("completion_tokens"),
                              time.monotonic() - t0), msg)
            except urllib.error.HTTPError as e:      # keep the server's reason: a vLLM 500 names the parser error
                detail = e.read().decode(errors="replace")[:500]
                if e.code == 500 and ModelOutputError.HARMONY in detail:
                    raise ModelOutputError(detail) from None
                last = ModelError(f"{e}: {detail}")
                time.sleep(1 + attempt)
            except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError) as e:
                last = e
                time.sleep(1 + attempt)
        raise ModelError(f"model call failed after {self.retries + 1} attempts: {last}")



class AnthropicModel:
    """Claude through the Anthropic Messages API (POST /v1/messages). No temperature: current Claude models reject
    sampling parameters; adaptive thinking is on by default and its depth is set with effort. Thinking blocks are not
    kept in the history (the agents append only the text), so every turn starts without the earlier reasoning.
    A refusal raises ModelError, and no fallback model is used, so the run measures this model only."""

    def __init__(self, model: str, base_url: str = "https://api.anthropic.com/v1", api_key_env: str | None = "ANTHROPIC_API_KEY",
                 max_tokens: int = 16000, effort: str | None = "medium", timeout_s: int = 300, retries: int = 2,
                 extra_body: dict | None = None):
        self.model, self.base_url = model, base_url.rstrip("/")
        self.api_key_env = api_key_env or "ANTHROPIC_API_KEY"
        self.params: dict = {"max_tokens": max_tokens}
        if effort:
            self.params["output_config"] = {"effort": effort}
        self.params.update(extra_body or {})
        self.timeout_s, self.retries = timeout_s, retries
        self.served_id: str | None = None

    def describe(self) -> dict:
        return {"provider": "anthropic", "id": self.model, "served_id": self.served_id,
                "endpoint": self.base_url, "params": dict(self.params), "weights_ref": None}

    def generate(self, messages: list[dict]) -> Reply:
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        msgs: list[dict] = []
        for m in messages:              # the API wants alternating turns: merge consecutive same-role messages
            if m["role"] == "system":
                continue
            if msgs and msgs[-1]["role"] == m["role"]:
                msgs[-1]["content"] += "\n\n" + m["content"]
            else:
                msgs.append({"role": m["role"], "content": m["content"]})
        payload = {"model": self.model, "messages": msgs, **self.params}
        if system:
            payload["system"] = system
        body = json.dumps(payload).encode()
        key = os.environ.get(self.api_key_env)
        if not key:
            raise ModelError(f"environment variable {self.api_key_env} is not set")
        headers = {"Content-Type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"}
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            t0 = time.monotonic()
            try:
                req = urllib.request.Request(f"{self.base_url}/messages", body, headers)
                with urllib.request.urlopen(req, timeout=self.timeout_s) as r:
                    data = json.load(r)
            except urllib.error.HTTPError as e:
                last = e
                if e.code not in (408, 409, 429, 500, 502, 503, 504, 529):
                    break                   # 4xx other than these will not succeed on retry
                time.sleep(int(e.headers.get("retry-after") or 0) or 2 * (attempt + 1))
                continue
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
                last = e
                time.sleep(1 + attempt)
                continue
            self.served_id = data.get("model", self.served_id)
            if data.get("stop_reason") == "refusal":
                raise ModelError(f"refusal: {data.get('stop_details')}")
            usage = data.get("usage") or {}
            text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
            return Reply(text, usage.get("input_tokens"), usage.get("output_tokens"), time.monotonic() - t0)
        detail = last.read().decode(errors="replace")[:300] if isinstance(last, urllib.error.HTTPError) else last
        raise ModelError(f"model call failed after {self.retries + 1} attempts: {detail}")

class ScriptedModel:
    """Returns canned replies. Used to test the harness without a real model."""

    def __init__(self, replies: list[str], name: str = "scripted"):
        self._replies, self._i, self.name = replies, 0, name

    def describe(self) -> dict:
        return {"provider": "scripted", "id": self.name, "served_id": None,
                "endpoint": None, "params": {}, "weights_ref": None}

    def generate(self, messages: list[dict]) -> Reply:
        text = self._replies[min(self._i, len(self._replies) - 1)]
        self._i += 1
        return Reply(text, 0, 0, 0.0)
