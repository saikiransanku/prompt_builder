import os
import time
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel

from ..paths import PROJECT_ROOT

load_dotenv(PROJECT_ROOT / ".env")


class LLMResponse(BaseModel):
    content: str
    model: str
    usage_prompt_tokens: int
    usage_completion_tokens: int
    latency_ms: int


class LLMClient:
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        """
        Initialize the LLM client.
        Supports generic OpenAI-compatible APIs such as OpenAI, Ollama, or vLLM.
        """
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            self.api_key = "dummy-key-for-local"

        self.base_url = base_url or os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        top_p: float = 1.0,
        max_tokens: int = 1024,
        seed: Optional[int] = 42,
    ) -> LLMResponse:
        """
        Call the LLM with deterministic defaults for evaluation workloads.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }

        if seed is not None:
            kwargs["seed"] = seed

        start_time = time.time()

        try:
            response = self.client.chat.completions.create(**kwargs)
            latency = int((time.time() - start_time) * 1000)

            content = response.choices[0].message.content or ""
            usage = response.usage

            return LLMResponse(
                content=content,
                model=response.model,
                usage_prompt_tokens=usage.prompt_tokens if usage else 0,
                usage_completion_tokens=usage.completion_tokens if usage else 0,
                latency_ms=latency,
            )
        except Exception as exc:
            latency = int((time.time() - start_time) * 1000)
            return LLMResponse(
                content=f'{{"error": "LLM API Call Failed: {exc}"}}',
                model=model,
                usage_prompt_tokens=0,
                usage_completion_tokens=0,
                latency_ms=latency,
            )
