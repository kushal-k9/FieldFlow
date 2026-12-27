"""LLM providers. The agent only depends on `LLMProvider`, never on a vendor SDK."""

import logging
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.core.exceptions import ExternalServiceError, ServiceUnavailableError

logger = logging.getLogger(__name__)


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON string produced by the model (validated later by the backend)


@dataclass
class LLMResponse:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLMProvider(Protocol):
    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMResponse: ...


class GroqLLM:
    """Groq chat completions with OpenAI-style function calling."""

    def __init__(self, api_key: str | None, model: str, temperature: float = 0.3):
        self.api_key = api_key
        self.model = model
        self.temperature = temperature
        self._client = None

    @property
    def client(self):
        if not self.api_key:
            raise ServiceUnavailableError("The AI assistant is not configured (set GROQ_API_KEY)")
        if self._client is None:
            from groq import Groq

            self._client = Groq(api_key=self.api_key, max_retries=2, timeout=60)
        return self._client

    def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> LLMResponse:
        from groq import GroqError

        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools or None,
                tool_choice="auto" if tools else None,
                temperature=self.temperature,
                max_completion_tokens=1024,
            )
        except GroqError as exc:
            logger.warning("Groq chat completion failed: %s", type(exc).__name__)
            raise ExternalServiceError("The AI assistant is temporarily unavailable. Please try again.") from exc

        message = completion.choices[0].message
        return LLMResponse(
            content=message.content,
            tool_calls=[
                ToolCall(id=call.id, name=call.function.name, arguments=call.function.arguments or "{}")
                for call in (message.tool_calls or [])
            ],
        )
