"""AI client implementations for OpenAI and Grok."""

import json
import logging
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)


def _extract_openai_output_text(data: dict[str, Any]) -> str:
    """Extract assistant text from OpenAI responses payloads."""
    output_text = data.get("output_text")
    if isinstance(output_text, str) and output_text:
        return output_text

    output = data.get("output", [])
    if isinstance(output, list):
        parts: list[str] = []
        for item in output:
            if not isinstance(item, dict) or item.get("type") != "message":
                continue
            for content in item.get("content", []):
                if not isinstance(content, dict):
                    continue
                if content.get("type") in ("output_text", "text"):
                    text = content.get("text")
                    if isinstance(text, str) and text:
                        parts.append(text)
        if parts:
            return "".join(parts)

    # Fallback for chat/completions-style payloads.
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return ""


class AIClient(ABC):
    """Abstract base class for AI clients."""

    @abstractmethod
    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 4096,
        conversation_id: str | None = None,
    ) -> tuple[str, str | None]:
        """
        Generate a completion.

        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt
            max_tokens: Maximum tokens to generate
            conversation_id: Optional conversation ID for multi-turn

        Returns:
            Tuple of (response_text, conversation_id)
        """
        pass


class OpenAIClient(AIClient):
    """OpenAI API client for GPT models."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.api_key = self.settings.openai_api_key
        self.model = self.settings.openai_model
        self.timeout = self.settings.openai_timeout_sec
        self.retries = self.settings.openai_retries

    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 4096,
        conversation_id: str | None = None,
    ) -> tuple[str, str | None]:
        """Generate a completion using OpenAI API."""
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not configured")

        if logger.isEnabledFor(logging.DEBUG):
            logger.debug("OpenAI request model=%s", self.model)

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_error = None
        for attempt in range(self.retries + 1):
            try:
                payload = {
                    "model": self.model,
                    "input": messages,
                    "max_output_tokens": max_tokens,
                }

                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        "https://api.openai.com/v1/responses",
                        headers=headers,
                        json=payload,
                    )
                    response.raise_for_status()
                    data = response.json()
                    content = _extract_openai_output_text(data)
                    if not content:
                        raise RuntimeError("OpenAI response missing output text")
                    return content, None
            except httpx.HTTPStatusError as e:
                last_error = e
                error_body = e.response.text[:500] if e.response is not None else ""
                logger.warning(
                    "OpenAI API error (attempt %s): %s body=%s",
                    attempt + 1,
                    e,
                    error_body,
                )
                if e.response.status_code >= 500:
                    continue  # Retry on server errors
                raise
            except httpx.TimeoutException as e:
                last_error = e
                logger.warning("OpenAI timeout (attempt %s): %s", attempt + 1, repr(e))
                continue
            except Exception as e:
                last_error = e
                logger.error(f"OpenAI unexpected error: {e}")
                raise

        raise RuntimeError(f"OpenAI API failed after {self.retries + 1} attempts: {last_error}")


class GrokClient(AIClient):
    """Grok API client for synthetic persona interviews."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.api_key = self.settings.grok_api_key
        self.model = self.settings.grok_model
        self.timeout = self.settings.grok_timeout_sec
        self.retries = self.settings.grok_retries
        # Store conversation histories for multi-turn
        self._conversations: dict[str, list[dict[str, str]]] = {}

    async def complete(
        self,
        prompt: str,
        system_prompt: str | None = None,
        max_tokens: int = 4096,
        conversation_id: str | None = None,
    ) -> tuple[str, str | None]:
        """Generate a completion using Grok API (xAI)."""
        if not self.api_key:
            raise ValueError("GROK_API_KEY not configured")

        # Build messages
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        # Add conversation history if continuing
        if conversation_id and conversation_id in self._conversations:
            messages.extend(self._conversations[conversation_id])

        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        last_error = None
        for attempt in range(self.retries + 1):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(
                        "https://api.x.ai/v1/chat/completions",
                        headers=headers,
                        json=payload,
                    )
                    response.raise_for_status()
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]

                    # Store in conversation history
                    if conversation_id:
                        if conversation_id not in self._conversations:
                            self._conversations[conversation_id] = []
                        self._conversations[conversation_id].append(
                            {"role": "user", "content": prompt}
                        )
                        self._conversations[conversation_id].append(
                            {"role": "assistant", "content": content}
                        )

                    return content, conversation_id
            except httpx.HTTPStatusError as e:
                last_error = e
                logger.warning(f"Grok API error (attempt {attempt + 1}): {e}")
                if e.response.status_code >= 500:
                    continue
                raise
            except httpx.TimeoutException as e:
                last_error = e
                logger.warning("Grok timeout (attempt %s): %s", attempt + 1, repr(e))
                continue
            except Exception as e:
                last_error = e
                logger.error(f"Grok unexpected error: {e}")
                raise

        raise RuntimeError(f"Grok API failed after {self.retries + 1} attempts: {last_error}")

    def clear_conversation(self, conversation_id: str) -> None:
        """Clear a conversation history."""
        if conversation_id in self._conversations:
            del self._conversations[conversation_id]

    def new_conversation(self) -> str:
        """Create a new conversation ID."""
        import uuid
        conv_id = str(uuid.uuid4())
        self._conversations[conv_id] = []
        return conv_id


# Singleton instances
_openai_client: OpenAIClient | None = None
_grok_client: GrokClient | None = None


def get_openai_client() -> OpenAIClient:
    """Get OpenAI client singleton."""
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAIClient()
    return _openai_client


def get_grok_client() -> GrokClient:
    """Get Grok client singleton."""
    global _grok_client
    if _grok_client is None:
        _grok_client = GrokClient()
    return _grok_client
