"""Small wrapper around the Anthropic SDK: one function, one call."""

import logging

import anthropic

from agent import config

logger = logging.getLogger(__name__)


def ask_claude(system: str, user: str, max_tokens: int = 2000) -> str:
    """Send one system + user message to Claude and return the response text."""
    if not config.ANTHROPIC_API_KEY:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add it to backend/.env (see .env.example)."
        )

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    response = client.messages.create(
        model=config.ANTHROPIC_MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
    )

    logger.info(
        "Claude call: model=%s input_tokens=%d output_tokens=%d stop_reason=%s",
        response.model,
        response.usage.input_tokens,
        response.usage.output_tokens,
        response.stop_reason,
    )
    return "".join(block.text for block in response.content if block.type == "text")
