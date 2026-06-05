from langgraph.checkpoint.memory import MemorySaver


def get_checkpointer():
    """
    Returns the checkpointer instance for the LangGraph workflow.
    Abstracted to allow easy switching to a database-backed checkpointer 
    (e.g., Postgres, Redis, Sqlite) in the future for production deployments.
    """
    return MemorySaver()
