import os
import requests
import fal_client
from dotenv import load_dotenv
from langchain_core.messages import SystemMessage, HumanMessage

from graph.state import State, GlobalImagePlan, ImageSpec
from graph.prompts import DECIDE_IMAGES_SYSTEM
from core.llm import planner_llm

load_dotenv()

# Ensure the Fal API key is loaded into the environment for fal_client
fal_key = os.getenv("FAL_KEY")
if fal_key:
    os.environ["FAL_KEY"] = fal_key


def merge_content(state: State) -> dict:
    """
    Collects all parallel section outputs, sorts them by ID,
    and assembles the final cohesive Markdown document.
    """
    plan = state["plan"]
    if not plan:
        raise ValueError("Assembler called but no Plan exists in state.")

    # Sort sections by their task ID (index 0 of the tuple)
    # This ensures Intro -> Body -> Conclusion flow.
    ordered_results = sorted(state["sections"], key=lambda x: x[0])

    # Extract only the Markdown content
    clean_sections = [content for _, content in ordered_results]

    # Join sections with H2-separation (handled by worker output)
    full_body = "\n\n".join(clean_sections).strip()

    # Prepend the H1 Title
    blog_title = plan.get("blog_title") if isinstance(plan, dict) else plan.blog_title
    final_md = f"# {blog_title}\n\n{full_body}"

    return {
        "merged_md": final_md,
        # Move to the next phase: Visual/Image Planning
    }


def decide_images_node(state: State) -> dict:
    """
    Analyzes the merged content to find optimal spots for technical diagrams.
    """
    decider = planner_llm.with_structured_output(GlobalImagePlan)

    try:
        image_plan: GlobalImagePlan = decider.invoke(
            [
                SystemMessage(content=DECIDE_IMAGES_SYSTEM),
                HumanMessage(content=f"Draft Markdown:\n\n{state['merged_md']}"),
            ]
        )

        return {
            "md_with_placeholders": image_plan.md_with_placeholders,
            "image_specs": [img.model_dump() for img in image_plan.images],
        }
    except Exception:
        # If image planning fails, we don't want to break the blog generation.
        # Fallback to returning the raw markdown.
        return {"md_with_placeholders": state["merged_md"], "image_specs": []}


def _fal_generate_image_bytes(spec: ImageSpec) -> bytes:
    """
    Generates technical visuals using FLUX.1 via Fal.ai.
    """
    # Define the request payload
    # Note: 'schnell' is ultra-fast; use 'dev' for higher complexity diagrams
    arguments = {
        "prompt": spec.prompt,
        "image_size": spec.size,  # e.g., "1024x1024"
        "num_inference_steps": 4,  # Optimized for schnell
        "sync_mode": True,
    }

    try:
        # Submit the request
        handler = fal_client.submit(
            "fal-ai/flux/schnell",
            arguments=arguments,
        )

        result = handler.get()
        image_url = result["images"][0]["url"]

        # Download the image bytes
        response = requests.get(image_url)
        response.raise_for_status()

        return response.content

    except Exception as e:
        raise RuntimeError(f"Fal.ai generation failed: {str(e)}")


def generate_image_orchestrator(spec: ImageSpec) -> bytes:
    """
    A resilient manager that tries Fal.ai
    """
    # Attempt 1: Fal.ai (FLUX) - Preferred for Technical Diagrams
    try:
        return _fal_generate_image_bytes(spec)
    except Exception as e:
        # logger.warning(f"Primary image provider (Fal) failed: {e}")
        pass


def generate_images_node(state: State) -> dict:
    """
    Iterates through image_specs, generates bytes, and saves them to disk.
    """
    specs = state.get("image_specs", [])
    updated_md = state["md_with_placeholders"]

    # Ensure images/ directory exists
    os.makedirs("images", exist_ok=True)

    for spec_dict in specs:
        spec = ImageSpec(**spec_dict)
        try:
            image_bytes = generate_image_orchestrator(spec)

            # Save image
            file_path = f"images/{spec.filename}"
            with open(file_path, "wb") as f:
                f.write(image_bytes)

            # Replace placeholder with Markdown image syntax
            markdown_tag = f"![{spec.alt}](images/{spec.filename})\n*{spec.caption}*"
            updated_md = updated_md.replace(spec.placeholder, markdown_tag)

        except Exception as e:
            # If all generation fails, remove the placeholder so it doesn't
            # show up as [[IMAGE_1]] in the final blog.
            updated_md = updated_md.replace(spec.placeholder, "")
            # logger.error(f"Failed to generate {spec.placeholder}: {e}")

    return {"final_post": updated_md}
