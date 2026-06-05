import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

# We use Llama 3.3 70B for most tasks as it's the current state-of-the-art open source model
# available on Groq, providing excellent reasoning, instruction following, and speed.

# 1. Router & Extraction (Fast, strict JSON, 0 temperature)
fast_llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0.0,
    max_retries=2,
)

# 2. Planner / Orchestrator (High reasoning, strict JSON, 0 temperature)
planner_llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0.0,
    max_retries=2,
)

# 3. Writer (More creative, higher temperature)
writer_llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0.3, # Slight creativity for writing
    max_retries=2,
)
