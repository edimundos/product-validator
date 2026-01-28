"""Prompt template rendering."""

import os
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.services.sanitizer import sanitize_inputs


# Get prompts directory
PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

# Jinja2 environment for prompt templates
_env: Environment | None = None


def get_prompt_env() -> Environment:
    """Get or create Jinja2 environment for prompts."""
    global _env
    if _env is None:
        _env = Environment(
            loader=FileSystemLoader(str(PROMPTS_DIR)),
            autoescape=select_autoescape(enabled_extensions=()),
            trim_blocks=True,
            lstrip_blocks=True,
        )
    return _env


def load_global_guard() -> str:
    """Load the global guard system prompt."""
    guard_path = PROMPTS_DIR / "global_guard.md"
    if guard_path.exists():
        return guard_path.read_text(encoding="utf-8")
    return ""


def render_prompt(
    template_name: str,
    inputs: dict[str, Any],
    include_global_guard: bool = True,
    sanitize: bool = True,
) -> tuple[str, dict[str, Any]]:
    """
    Render a prompt template with inputs.

    Args:
        template_name: Name of the template file (e.g., 'step_A_problem_draft.md')
        inputs: Dictionary of input values to render
        include_global_guard: Whether to prepend the global guard
        sanitize: Whether to sanitize inputs for forbidden terms

    Returns:
        Tuple of (rendered_prompt, sanitized_inputs)
    """
    env = get_prompt_env()

    # Sanitize inputs if requested
    if sanitize:
        sanitized = sanitize_inputs(inputs)
    else:
        sanitized = inputs

    # Load and render template
    try:
        template = env.get_template(template_name)
        rendered = template.render(**sanitized)
    except Exception as e:
        # If template doesn't exist, create a simple prompt
        rendered = f"Process the following inputs:\n\n{sanitized}"

    # Prepend global guard if requested
    if include_global_guard:
        guard = load_global_guard()
        if guard:
            rendered = f"{guard}\n\n---\n\n{rendered}"

    return rendered, sanitized


def list_prompt_templates() -> list[str]:
    """List all available prompt templates."""
    if not PROMPTS_DIR.exists():
        return []
    return [f.name for f in PROMPTS_DIR.glob("*.md")]


def get_prompt_template_content(template_name: str) -> str | None:
    """Get the raw content of a prompt template."""
    template_path = PROMPTS_DIR / template_name
    if template_path.exists():
        return template_path.read_text(encoding="utf-8")
    return None
