"""Tool: search the menu by description."""

from strands import tool

from agent import rag


@tool
def search_menu(query: str) -> dict:
    """Find dishes by craving or description, e.g. "something spicy".

    Use an English query. For pairs frequently bought together use suggest_bundles.
    """
    matches = rag.search(rag.ensure_index(), query, top_k=3)
    return {"query": query, "matches": matches}
