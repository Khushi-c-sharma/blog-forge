from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage

from graph.state import State, RouterDecision
from graph.prompts import ROUTER_SYSTEM_PROMPT
from core.llm import fast_llm


def router_node(state: State) -> dict:
    """
    Refined Router: Uses 'as_of' for recency awareness and strictly
    adheres to the RouterDecision schema.
    """
    topic = state["topic"]
    as_of = state.get("as_of", datetime.now().strftime("%Y-%m-%d"))  # [cite: 20]

    decider = fast_llm.with_structured_output(RouterDecision)

    try:
        # Injecting 'as_of' date context into the prompt for better mode selection
        decision: RouterDecision = decider.invoke(
            [
                SystemMessage(content=ROUTER_SYSTEM_PROMPT),
                HumanMessage(content=f"Topic: {topic}\nCurrent Date: {as_of}"),
            ]
        )
    except Exception as e:
        # Production-grade fallback to 'hybrid' on failure [cite: 101, 102]
        return {
            "needs_research": True,
            "mode": "hybrid",
            "queries": [topic],
            "plan": None,  # Ensure state consistency
        }

    # Deduplicate and cap queries
    queries = list(dict.fromkeys(q.strip() for q in decision.queries if q.strip()))[
        :8
    ]  # [cite: 103]

    return {
        "needs_research": decision.needs_research,
        "mode": decision.mode,
        "queries": queries,
        # We store the specific decision for the Orchestrator to see the 'reason'
    }


def route_next(state: State) -> str:
    """
    Conditional edge evaluated after the router node.

    Returns the name of the next node to execute. Defaults to 'orchestrator'
    so that a missing or falsy needs_research value never stalls the graph.
    """
    if state.get("needs_research"):
        return "research"
    return "orchestrator"
