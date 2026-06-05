from langchain_core.messages import SystemMessage, HumanMessage

from graph.state import Task, EvidenceItem
from graph.prompts import WORKER_SYSTEM_PROMPT
from core.llm import writer_llm


def worker_node(payload: dict) -> dict:
    """
    Writes a specific section of the blog post in parallel.

    This node receives a subset of the global state via the 'Send' object.
    It enforces strict adherence to the section's 'goal', 'bullets', and
    'word_count' requirements.
    """
    # Re-instantiate models for internal validation
    task = Task(**payload["task"])
    # Note: We use a simplified plan view or metadata to save tokens
    plan_meta = payload.get("plan_metadata", {})
    evidence = [EvidenceItem(**e) for e in payload.get("evidence", [])]

    # Prepare Markdown prompts
    bullets_text = "\n- " + "\n- ".join(task.bullets)

    # Format evidence with numeric indices to assist the LLM with
    # [Source Title][N] citation style defined in the WORKER_SYSTEM_PROMPT.
    evidence_text = "\n".join(
        f"[{i+1}] {e.title} — {e.url}\n    Snippet: {e.snippet[:200]}"
        for i, e in enumerate(evidence)
    )

    # Use a high-quality model for writing; temperature 0.3 for a bit of
    # creative flair while maintaining grounding.
    response = writer_llm.invoke(
        [
            SystemMessage(content=WORKER_SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"CONTEXT:\n"
                    f"Blog Title: {plan_meta.get('blog_title')}\n"
                    f"Audience: {plan_meta.get('audience')}\n"
                    f"Topic: {payload['topic']}\n\n"
                    f"SECTION TASK:\n"
                    f"Title: {task.title}\n"
                    f"Goal: {task.goal}\n"
                    f"Target Word Count: {task.target_words}\n"
                    f"Instructions: {bullets_text}\n\n"
                    f"GROUNDING EVIDENCE:\n{evidence_text}\n"
                )
            ),
        ]
    )

    section_md = response.content.strip()

    # The reducer (operator.add) expects a list.
    # We return the ID for deterministic sorting later.
    return {"sections": [(task.id, section_md)]}
