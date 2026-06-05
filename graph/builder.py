from langgraph.graph import StateGraph, START, END

from graph.state import State
from graph.nodes import (
    router_node,
    route_next,
    research_node,
    orchestrator_node,
    fanout,
    worker_node,
    merge_content,
    decide_images_node,
    generate_images_node,
)
from graph.hitl import get_checkpointer

# --- 1. Reducer Subgraph (Post-Processing & Visuals) ---
def build_reducer() -> StateGraph:
    reducer_builder = StateGraph(State)
    reducer_builder.add_node("merge_content", merge_content)
    reducer_builder.add_node("decide_images", decide_images_node)
    reducer_builder.add_node("generate_images", generate_images_node)

    reducer_builder.add_edge(START, "merge_content")
    reducer_builder.add_edge("merge_content", "decide_images")
    reducer_builder.add_edge("decide_images", "generate_images")
    reducer_builder.add_edge("generate_images", END)

    return reducer_builder


# --- 2. Main Orchestration Graph ---
def build_workflow() -> StateGraph:
    workflow = StateGraph(State)

    # Compile subgraph
    reducer_subgraph = build_reducer().compile()

    # Add Nodes
    workflow.add_node("router", router_node)
    workflow.add_node("research", research_node)
    workflow.add_node("orchestrator", orchestrator_node)
    workflow.add_node("worker", worker_node)
    workflow.add_node("reducer", reducer_subgraph)

    # Define Logic Flow
    workflow.add_edge(START, "router")

    # Conditional Edge: Should we search or go straight to planning?
    workflow.add_conditional_edges(
        "router", route_next, {"research": "research", "orchestrator": "orchestrator"}
    )

    workflow.add_edge("research", "orchestrator")

    # Map-Reduce: Fanout into workers based on the plan
    workflow.add_conditional_edges("orchestrator", fanout, ["worker"])

    # Parallel workers join back into the reducer
    workflow.add_edge("worker", "reducer")
    workflow.add_edge("reducer", END)

    return workflow


# --- 3. Persistence & HITL Compilation ---
workflow = build_workflow()

app = workflow.compile(
    checkpointer=get_checkpointer(),
    interrupt_before=[
        "worker"
    ],  # Breakpoint: Human reviews the plan before writing starts
)
