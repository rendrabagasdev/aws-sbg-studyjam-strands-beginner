"""Strands starter agent wired to an OpenAI-compatible endpoint via LiteLLM."""

import os

from strands import Agent

from agent.chat_model import ChatModel
from tools import get_current_date, list_food, my_tool, search_menu

DEFAULT_MODEL = "netra-deepseek"


def resolve_model_name(raw_model: str | None = None) -> str:
    """Return a LiteLLM model string routed through the OpenAI-compatible protocol."""
    model = (
        raw_model if raw_model is not None else os.environ.get("LLM_MODEL", "")
    ).strip() or DEFAULT_MODEL
    return model if model.startswith("openai/") else f"openai/{model}"


def build_model() -> ChatModel:
    """Connect LiteLLM to an OpenAI-compatible router or endpoint."""
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "LLM_API_KEY is not set. Copy agent/.env.example to agent/.env "
            "and set LLM_API_KEY and LLM_BASE_URL."
        )
    base_url = os.environ.get("LLM_BASE_URL", "").strip()
    if not base_url:
        raise RuntimeError(
            "LLM_BASE_URL is not set. Copy agent/.env.example to agent/.env "
            "and set LLM_API_KEY and LLM_BASE_URL."
        )
    return ChatModel(
        client_args={"api_key": api_key, "api_base": base_url, "num_retries": 1},
        model_id=resolve_model_name(),
        stream=False,
    )


INSTRUCTION = """
You work at Warung Nirmala, a small Indonesian restaurant.

Use a tool whenever one fits the question, and answer from its result.
Never make up dishes or prices. Include the price when you mention a dish.
Answer in the user's language. For bundle ideas, report the number of orders
and distinct members, and label totals as regular prices, without a discount.
If no tool fits, answer briefly, and say so when you do not know.
""".strip()


def build_agent() -> Agent:
    return Agent(
        name="date_agent",
        description="Answers date and menu questions and suggests bundles from member orders.",
        model=build_model(),
        system_prompt=INSTRUCTION,
        # Remove the "#" in front of a tool to switch it on.
        tools=[
            get_current_date,
            list_food,
            search_menu,
            my_tool,
        ],
        callback_handler=None,  # run.py prints the answer itself
        retry_strategy=None,  # build_model() already retries once
    )


def __getattr__(name: str):
    # run.py looks up `root_agent` on the package. Building it lazily keeps
    # `import agent.agent` free of an API key or endpoint requirement.
    if name == "root_agent":
        return build_agent()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
