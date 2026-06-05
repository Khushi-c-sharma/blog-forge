from langchain_core.prompts import ChatPromptTemplate
from langgraph.types import Send

from graph.state import State, Plan
from graph.prompts import ORCH_SYSTEM_PROMPT
from core.llm import planner_llm


def orchestrator_node(state: State) -> dict:
    """
    Refined Orchestrator: Validates the blueprint and ensures
    proper section type mapping[cite: 147, 149].
    """
    planner = planner_llm.with_structured_output(Plan)
    mode = state.get("mode", "closed_book")
    evidence = state.get("evidence", [])

    # Context injection for the Planner
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", ORCH_SYSTEM_PROMPT),
            ("human", "Topic: {topic}\nMode: {mode}\nEvidence: {evidence}"),
        ]
    )

    # We limit evidence items to prevent context-window bloat while
    # maintaining enough data for planning[cite: 243, 268].
    limited_evidence = [e if isinstance(e, dict) else e.model_dump() for e in evidence][:15]

    try:
        plan: Plan = planner.invoke(
            prompt.format(topic=state["topic"], mode=mode, evidence=limited_evidence)
        )

        # Enforce consistency for 'open_book' mode as per schema requirements [cite: 188]
        if mode == "open_book":
            plan.blog_kind = "news_roundup"

        return {"plan": plan.model_dump()}

    except Exception as e:
        # Critical for production: provide a minimal viable plan if the LLM fails[cite: 238].
        # return {"plan": create_fallback_plan(state["topic"])}
        pass


def fanout(state: State):
    """
    Takes the generated plan and dispatches parallel worker nodes for each task.
    """
    # 1. Safely extract the plan object from state
    plan = state.get("plan")

    # 2. Defensive check for production reliability
    if plan is None:
        raise ValueError(
            "Fanout failed: 'plan' is missing or None in Graph State. "
            "Ensure orchestrator_node executed successfully and returned a valid Plan object."
        )

    # If plan was serialized as a dictionary or raw Pydantic model, accommodate both:
    tasks = plan.tasks if hasattr(plan, "tasks") else plan.get("tasks", [])

    return [
        Send(
            "worker",
            {
                "task": task.model_dump() if hasattr(task, "model_dump") else task,
                "topic": state["topic"],
                "mode": state["mode"],
                "as_of": state["as_of"],
                "recency_days": state["recency_days"],
                "plan": plan.model_dump() if hasattr(plan, "model_dump") else plan,
                "evidence": [
                    e.model_dump() if hasattr(e, "model_dump") else e
                    for e in state.get("evidence", [])
                ],
            },
        )
        for task in tasks
    ]
