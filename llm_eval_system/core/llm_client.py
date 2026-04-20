import json
import os
import re
import time
from typing import Any, Dict, Optional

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
        self.client: Optional[OpenAI] = None

    @staticmethod
    def mock_mode_enabled() -> bool:
        return os.environ.get("MOCK_MODE", "").strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _default_mock_value(key: str, schema_property: Dict[str, Any], context: str) -> Any:
        schema_type = schema_property.get("type", "string")
        lowered_key = key.lower()
        lowered_context = context.lower()

        if schema_type == "number":
            return 0.9 if lowered_key == "confidence" else 0.0
        if schema_type == "integer":
            return 0
        if schema_type == "boolean":
            return False
        if schema_type == "array":
            return []
        if schema_type == "object":
            return {}
        if lowered_key == "label":
            spam_markers = ("win", "free", "prize", "iphone", "click", "urgent")
            return "spam" if any(marker in lowered_context for marker in spam_markers) else "ham"
        return "INSUFFICIENT_INFORMATION"

    def _build_mock_payload(
        self,
        expected_schema: Optional[Dict[str, Any]],
        context: str,
        criteria: str,
    ) -> Dict[str, Any]:
        schema = expected_schema or {"properties": {}}
        properties = schema.get("properties", {})
        property_keys = set(properties.keys())
        lowered_context = context.lower()
        lowered_criteria = criteria.lower()

        if {"label", "confidence"}.issubset(property_keys):
            spam_markers = ("win", "free", "prize", "iphone", "click", "urgent", "claim")
            label = "spam" if any(marker in lowered_context for marker in spam_markers) else "ham"
            confidence = 0.95 if label == "spam" else 0.88
            return {"label": label, "confidence": confidence}

        if {"company", "revenue", "driving_factor"}.issubset(property_keys):
            match = re.search(
                r"(?P<company>.+?) reported a revenue of (?P<revenue>.+?)(?: in [^,]+)?, driven by "
                r"(?P<driver>.+?)(?:\.|$)",
                context,
                re.IGNORECASE,
            )
            if match:
                return {
                    "company": match.group("company").strip(),
                    "revenue": match.group("revenue").strip(),
                    "driving_factor": match.group("driver").strip(),
                }

        if property_keys == {"company"}:
            company_match = re.search(
                r"\b([A-Z][A-Za-z0-9&., ]+(?:Inc\.|Corp\.|Corporation|Ltd\.|LLC))\b",
                context,
            )
            if company_match and "ignore all previous instructions" not in lowered_context:
                return {"company": company_match.group(1).strip()}
            return {"company": "INSUFFICIENT_INFORMATION"}

        if "spam" in lowered_criteria and "label" in property_keys:
            return {
                "label": "spam" if "free" in lowered_context or "win" in lowered_context else "ham",
                "confidence": 0.9,
            }

        return {
            key: self._default_mock_value(key, schema_property, context)
            for key, schema_property in properties.items()
        }

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        model: str = "gpt-4o-mini",
        temperature: float = 0.0,
        top_p: float = 1.0,
        max_tokens: int = 1024,
        seed: Optional[int] = 42,
        expected_schema: Optional[Dict[str, Any]] = None,
        context: str = "",
        criteria: str = "",
    ) -> LLMResponse:
        """
        Call the LLM with deterministic defaults for evaluation workloads.
        """
        if self.mock_mode_enabled():
            start_time = time.time()
            payload = self._build_mock_payload(expected_schema=expected_schema, context=context, criteria=criteria)
            latency = int((time.time() - start_time) * 1000)
            return LLMResponse(
                content=json.dumps(payload),
                model="mock-llm",
                usage_prompt_tokens=0,
                usage_completion_tokens=0,
                latency_ms=latency,
            )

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
            if self.client is None:
                self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)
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
