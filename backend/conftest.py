"""Shared pytest fixtures for generated tests."""

import os

import pytest

# Set by agent.executor when a run should use the saved login (auth.json).
STORAGE_STATE_ENV = "PW_STORAGE_STATE"


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict) -> dict:
    """Load the saved storage state into every browser context, if requested."""
    storage_state = os.getenv(STORAGE_STATE_ENV)
    if storage_state:
        return {**browser_context_args, "storage_state": storage_state}
    return browser_context_args
