from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from text_generator import generate_text
from image_generator import generate_image
from prompts import parse_visual_meta
from overlay_text import overlay_text

app = FastAPI(
    title="Insurance GenAI",
    description="LLM-guided multimodal insurance concept visualizer.",
    version="2.0.0",
)

class ConceptRequest(BaseModel):
    concept: str

@app.get("/")
def home():
    return {"message": "Insurance GenAI API v2 — LLM-guided image generation running."}

@app.post("/generate")
def generate_content(request: ConceptRequest):
    concept = request.concept.strip()

    if not concept:
        raise HTTPException(
            status_code=400,
            detail="Concept cannot be empty."
        )

    try:
        # Step 1 — Generate explanation + visual brief
        structured_text = generate_text(concept)

        # Step 2 — Parse visual metadata
        visual_meta = parse_visual_meta(structured_text)

        # Step 3 — Generate base image
        raw_image = generate_image(concept, structured_text)

        # Step 4 — Overlay explanation text onto image
        image_base64 = raw_image.split(",")[1]

        final_image = overlay_text(
            image_base64,
            structured_text
        )

        image = f"data:image/png;base64,{final_image}"

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    return {
        "concept": concept,
        "explanation": structured_text,
        "visual_meta": visual_meta,
        "image": image,
    }