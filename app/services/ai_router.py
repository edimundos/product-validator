"""AI router for task-based model selection."""

from typing import Literal

from app.services.ai_clients import AIClient, get_openai_client, get_grok_client


TaskType = Literal[
    "drafting_structured_artifacts",
    "critique_flags",
    "persona_interviews",
    "extraction",
    "synthesis",
]


def get_client_for_task(task: TaskType) -> tuple[AIClient, str]:
    """
    Get the appropriate AI client for a task type.

    Returns:
        Tuple of (client, model_name)
    """
    if task == "persona_interviews":
        client = get_grok_client()
        return client, client.model
    else:
        # All other tasks use OpenAI
        client = get_openai_client()
        return client, client.model


def get_client_by_provider(provider: str) -> AIClient:
    """Get a client by provider name."""
    if provider == "grok":
        return get_grok_client()
    elif provider == "openai":
        return get_openai_client()
    else:
        raise ValueError(f"Unknown provider: {provider}")
