"""
ai_suggestions.py
------------------
Generates the first-draft (AI-suggested) alt text for images and
descriptive text for vague link labels ("click here", "read more"...).

Two modes:

1. LOCAL MODELS (recommended for the real project demo)
   If the `transformers` + `torch` packages are installed, this module
   will lazily load:
     - Salesforce/blip-image-captioning-base  -> image -> caption
     - google/flan-t5-base                    -> vague link text -> rewrite
   The first run downloads the models from Hugging Face (needs internet).

2. HEURISTIC FALLBACK (works with zero extra installs)
   If those packages/models are not available, simple rule-based
   suggestions are produced instead, and the reviewer is expected to
   fill in the real description on the review screen. This keeps the
   whole pipeline runnable out of the box.

Either way, every suggestion is treated as a *draft* -- the Flask app
always sends it to a human review screen before the final PDF is built,
which is the core accessibility safeguard described in the project.
"""

import base64
import io
import re

_blip_model = None
_blip_processor = None
_flan_pipeline = None

VAGUE_LINK_PHRASES = {
    "click here", "read more", "here", "link", "this link",
    "more", "learn more", "see more", "download", "this",
}


def _try_load_blip():
    global _blip_model, _blip_processor
    if _blip_model is not None:
        return True
    try:
        from transformers import BlipProcessor, BlipForConditionalGeneration
        _blip_processor = BlipProcessor.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )
        _blip_model = BlipForConditionalGeneration.from_pretrained(
            "Salesforce/blip-image-captioning-base"
        )
        return True
    except Exception:
        return False


def _try_load_flan():
    global _flan_pipeline
    if _flan_pipeline is not None:
        return True
    try:
        from transformers import pipeline
        _flan_pipeline = pipeline("text2text-generation", model="google/flan-t5-base")
        return True
    except Exception:
        return False


def generate_alt_text(data_uri, image_index):
    """Return a draft alt-text string for one image (data URI)."""
    if _try_load_blip():
        try:
            from PIL import Image
            header, encoded = data_uri.split(",", 1)
            image_bytes = base64.b64decode(encoded)
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            inputs = _blip_processor(image, return_tensors="pt")
            out = _blip_model.generate(**inputs, max_new_tokens=30)
            caption = _blip_processor.decode(out[0], skip_special_tokens=True)
            return caption.strip().capitalize()
        except Exception:
            pass  # fall through to heuristic

    # Heuristic fallback -- return an empty draft rather than baking a
    # bracketed placeholder like "[Describe image 1 here]" into the text.
    # The review screen visually flags empty fields instead, so nothing
    # ends up looking like leftover template wording in the final PDF.
    return ""


def generate_link_text(original_text, href):
    """Return a draft descriptive label for a hyperlink."""
    cleaned = (original_text or "").strip().lower()

    if cleaned and cleaned not in VAGUE_LINK_PHRASES:
        return original_text  # already descriptive, keep as-is

    if _try_load_flan():
        try:
            prompt = (
                f"Rewrite this hyperlink text to be descriptive and accessible. "
                f"Original link text: '{original_text}'. URL: {href}. "
                f"Return only the new short link text."
            )
            result = _flan_pipeline(prompt, max_new_tokens=16)[0]["generated_text"]
            result = result.strip().strip('"')
            if result:
                return result
        except Exception:
            pass

    # Heuristic fallback: build something more descriptive than "click here"
    guess = _guess_from_url(href)
    return guess or ""


def _guess_from_url(href):
    match = re.search(r"([^/]+)\.\w+$", href)
    if match:
        return match.group(1).replace("-", " ").replace("_", " ").strip().capitalize()
    domain = re.sub(r"^https?://(www\.)?", "", href).split("/")[0]
    return domain if domain else None
