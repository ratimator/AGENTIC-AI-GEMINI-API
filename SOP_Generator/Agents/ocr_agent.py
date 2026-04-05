from pathlib import Path
from typing import List
import base64
import sys
import os
from dotenv import load_dotenv

load_dotenv()
os.getenv("GOOGLE_API_KEY")  # Ensure API key is loaded
os.getenv("POPPLER_PATH")  # Ensure Poppler path is loaded
try:
    from pdf2image import convert_from_path  # type: ignore
except Exception:
    convert_from_path = None  # type: ignore


def _call_google_genai_vision(base64_image: str) -> str:
    """Send a single base64-encoded image to Google GenAI vision-text-bison.

    Note: This function assumes the `google-genai` package is installed and
    that the environment variable `GOOGLE_API_KEY` or application default
    credentials are available. If your environment uses a service account
    file, set `GOOGLE_APPLICATION_CREDENTIALS` accordingly.
    """
    try:
        import google.genai as genai
    except Exception as e:
        raise RuntimeError("google-genai package is required. Install `google-genai`.") from e

    # The GenAI vision OCR model name is `vision-text-bison`.
    # We call the predict/response method with an image input. The exact
    # signature may vary with SDK versions; adjust if needed.
    try:
        response = genai.predict( # type: ignore
            model="vision-text-bison",
            # Provide the image as base64 inside the input structure
            inputs=[{"image": {"content": base64_image}}],
        )
        # Extract text from response; SDK may return different shapes.
        if hasattr(response, "candidates") and response.candidates:
            return response.candidates[0].content
        # Fallback: stringify
        return str(response)
    except Exception as e:
        raise RuntimeError("Failed to call Google GenAI vision model") from e


def ocr_pdf_with_genai(path: str, dpi: int = 300) -> str:
    """Convert PDF pages to images and run OCR using Google GenAI.

    Requires Python packages: `pdf2image`, `pillow`, `python-dotenv`, and `google-genai`.
    Also requires configuring credentials (see README or set `GOOGLE_API_KEY`).
    """
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"PDF not found: {path}")

    try:
        from pdf2image import convert_from_path
        from io import BytesIO
    except Exception as e:
        raise RuntimeError("Missing Python PDF/image dependencies. Install pdf2image and pillow") from e

    images = convert_from_path(p.as_posix(), dpi=dpi)
    texts: List[str] = []
    for img in images:
        bio = BytesIO()
        img.save(bio, format="PNG")
        b = bio.getvalue()
        b64 = base64.b64encode(b).decode("utf-8")
        page_text = _call_google_genai_vision(b64)
        texts.append(page_text)
    return "\n\n".join(texts)


if __name__ == '__main__':
    import os, sys
    if len(sys.argv) < 2:
        print("Usage: python ocr_agent.py <file.pdf>")
        sys.exit(1)
    pdf = sys.argv[1]
    try:
        out = ocr_pdf_with_genai(pdf)
        print(out)
    except Exception as e:
        print("Error:", e)
""