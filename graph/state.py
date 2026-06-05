from typing import List, Optional, Literal, Annotated, TypedDict
from datetime import datetime
import operator
from pydantic import BaseModel, Field, HttpUrl, field_validator

# -----------------------------
# Domain Entities
# -----------------------------


class Task(BaseModel):
    """Represents a single section or structural unit of the blog."""

    id: int = Field(
        ..., description="Unique sequential ID for the section starting from 1."
    )
    title: str = Field(
        ..., description="Subheading or technical title for this section."
    )
    goal: str = Field(
        ...,
        description="Clear operational intent outlining what this section must accomplish.",
    )
    bullets: List[str] = Field(
        default_factory=list,
        description="Key conceptual points, facts, or technical arguments to cover. Provide between 2 and 6 items.",
    )
    target_words: int = Field(
        default=300,
        ge=100,
        le=1000,
        description="Target word length for this specific section.",
    )
    requires_research: bool = Field(
        default=False,
        description="Set to true if this section requires external verified factual evidence lookup.",
    )
    requires_code: bool = Field(
        default=False,
        description="Set to true if this section requires code blocks or implementation examples.",
    )
    tags: List[str] = Field(
        default_factory=list,
        description="Metadata labels for categorization (e.g., 'intro', 'tutorial', 'benchmarks').",
    )

    @field_validator("bullets", mode="after")
    @classmethod
    def enforce_and_pad_bullets(cls, v: List[str]) -> List[str]:
        """
        Production-grade defensive guard.
        Instead of crashing on min_length constraints, automatically pads empty or small lists
        so the LLM workflow never breaks mid-execution.
        """
        # If the LLM completely omitted bullets or returned empty
        if not v:
            return [
                "Overview and contextual background.",
                "Core architectural deep dive.",
            ]

        # If it generated only 1 bullet point, safely pad it to pass structural validation
        if len(v) == 1:
            v.append("Detailed analysis and breakdown of related technical trade-offs.")

        # If it exceeded max_length, slice it safely instead of raising a ValidationError
        if len(v) > 6:
            # logger.warning(f"LLM generated {len(v)} bullets. Truncating down to 6 to preserve density metrics.")
            return v[:6]

        return v


class Plan(BaseModel):
    """The architectural blueprint for the blog post orchestration graph."""

    blog_title: str = Field(
        ...,
        description="Compelling, SEO-optimized title for the comprehensive blog article.",
    )
    audience: str = Field(
        ...,
        description="Target technical persona or reader audience profile (e.g., 'Senior DevOps Engineers').",
    )
    tone: str = Field(
        default="professional yet conversational",
        description="Stylistic tone framework for writing guiding instructions.",
    )
    blog_kind: Literal[
        "explainer", "tutorial", "news_roundup", "comparison", "system_design"
    ] = Field(
        default="explainer",
        description="The structural format style classification for this content asset.",
    )
    seo_keywords: List[str] = Field(
        default_factory=list,
        description="A list of 3-5 primary high-intent SEO keyword targets to optimize the content.",
    )
    tasks: List[Task] = Field(
        ...,
        description="Sequential list of discrete section writing execution steps covering the full article.",
    )

    @field_validator("tasks", mode="after")
    @classmethod
    def validate_task_sequence(cls, v: List[Task]) -> List[Task]:
        """Ensures that tasks are ordered sequentially by ID properly for parallel sending operations."""
        if not v:
            raise ValueError(
                "The orchestration plan must contain at least one writing execution Task."
            )

        # Enforce clean sequential order sorting to prevent parallel fanout collisions
        return sorted(v, key=lambda t: t.id)


class EvidenceItem(BaseModel):
    """A verified piece of information retrieved from the web."""

    title: str
    url: HttpUrl
    published_at: Optional[str] = None
    snippet: str
    content: Optional[str] = Field(None, description="Full text if scraped.")
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)


class EvidencePack(BaseModel):
    evidence: List[EvidenceItem] = Field(default_factory=list)


# -----------------------------
# Decision & Logic Schemas
# -----------------------------


class RouterDecision(BaseModel):
    """Determines the workflow path based on query complexity."""

    needs_research: bool
    mode: Literal["closed_book", "hybrid", "open_book"]
    reason: str
    queries: List[str] = Field(
        default_factory=list, description="Search queries for the Researcher."
    )


class Critique(BaseModel):
    """Structured feedback from the Critic agent."""

    is_satisfactory: bool
    critique_points: List[str]
    hallucination_warnings: List[str]
    suggested_edits: Optional[str]


# -----------------------------
# Media & Assets
# -----------------------------


class ImageSpec(BaseModel):
    """Specifications for AI-generated visual assets."""

    placeholder: str = Field(..., description="Identifier like [[IMAGE_1]]")
    filename: str
    alt: str = Field(..., max_length=125)
    caption: str
    prompt: str = Field(..., description="High-fidelity prompt for DALL-E/Nano Banana.")
    style: Literal["photorealistic", "vector_art", "technical_diagram", "3d_render"] = (
        "technical_diagram"
    )


class GlobalImagePlan(BaseModel):
    md_with_placeholders: str
    images: List[ImageSpec]


# -----------------------------
# Graph State
# -----------------------------


class State(TypedDict):
    """
    The Global State for the LangGraph workflow.
    Uses 'operator.add' for 'sections' to enable parallel generation.
    """

    topic: str
    # Orchestration
    mode: str
    needs_research: bool
    queries: List[str]
    evidence: List[EvidenceItem]
    plan: Optional[Plan]

    # Metadata
    as_of: str  # Today's date for recency checking
    recency_days: int

    # Parallel Worker Output
    # Sections are stored as tuples of (id, markdown_content) to ensure correct ordering during merge
    sections: Annotated[List[tuple[int, str]], operator.add]

    # Assembly & Assets
    merged_md: str
    md_with_placeholders: str
    image_specs: List[ImageSpec]

    # Quality Control
    critique: Optional[Critique]
    revision_count: int

    # Final Output
    final_post: str
    seo_metadata: dict
