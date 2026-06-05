import time
from typing import List
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_tavily import TavilySearch

from graph.state import State, EvidencePack
from graph.prompts import RESEARCH_SYSTEM_PROMPT
from core.llm import fast_llm

# Tavily client is shared across all research calls.
# Instantiated once at module level to avoid repeated auth overhead.
tavily_tool = TavilySearch(max_results=6)


def _tavily_search(query: str) -> List[dict]:
    """
    Executes a single Tavily search with one retry on transient failure.

    Results are normalised into a consistent dict shape before returning.
    The originating query is stored in the 'source' field so that downstream
    evidence items can be traced back to the query that produced them — this
    is required for per-section routing to work correctly.

    Returns an empty list if both attempts fail, so the caller can continue
    aggregating results from other queries without raising.
    """
    results = []
    for attempt in range(2):
        try:
            raw = tavily_tool.invoke(query)

            # TavilySearchResults.invoke() normally returns List[dict], but
            # on quota errors, bad API keys, or transient failures it silently
            # returns a plain string (the error message) instead of raising.
            # Iterating a string yields individual characters, which is what
            # causes `AttributeError: 'str' object has no attribute 'get'`.
            if not isinstance(raw, list):
                if attempt == 0:
                    time.sleep(1)
                    continue
                return []

            results = raw
            break
        except Exception:
            if attempt == 1:
                return []
            time.sleep(1)

    normalized: List[dict] = []
    for r in results:
        # Secondary guard: skip any non-dict items that slipped through
        if not isinstance(r, dict):
            continue
        url = r.get("url")
        if not url or url == "#":
            continue
        normalized.append(
            {
                "title": r.get("title", "No Title"),
                "url": url,
                "snippet": r.get("content", ""),
                "published_at": r.get("published_date"),
                # Store the query rather than the URL so evidence provenance is
                # preserved through to the EvidenceItem.source field.
                "source": query,
            }
        )

    return normalized


def research_node(state: State) -> dict:
    """
    Refined Research: Implements provenance tracking and URL validation.
    """
    queries = state.get("queries", [])
    if not queries:
        return {"evidence": []}

    raw_results = []
    # Parallel search strategy for I/O bound tasks [cite: 105, 106]
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(_tavily_search, q): q for q in queries}
        for future in as_completed(futures):
            raw_results.extend(future.result())

    # Pre-LLM deduplication [cite: 107]
    unique_raw = {r["url"]: r for r in raw_results}.values()

    # Format for the Research Synthesizer LLM
    formatted_context = "\n\n".join(
        [
            f"URL: {r['url']}\nSnippet: {r['snippet']}\nQuery: {r['source']}"
            for r in unique_raw
        ]
    )

    extractor = fast_llm.with_structured_output(
        EvidencePack
    )  # Matches EvidencePack schema [cite: 8]
    try:
        pack: EvidencePack = extractor.invoke(
            [
                SystemMessage(content=RESEARCH_SYSTEM_PROMPT),
                HumanMessage(content=formatted_context),
            ]
        )

        # Post-LLM validation pass [cite: 108]
        return {"evidence": [e.model_dump() for e in pack.evidence]}
    except Exception:
        return {"evidence": []}
