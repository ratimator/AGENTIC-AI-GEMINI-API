from pydantic import BaseModel
import os
from typing import Optional

from .pdf_agent import extract_pdf_text
from .toc_agent import generate_toc_from_text
import os

genai = None
anthropic = None


class AgentConfig(BaseModel):
    provider: str = "google"
    model_name: str = "gemini-1.0"
    temperature: float = 0.2


class AgentWrapper:
    """Simple agent that extracts PDF text and generates TOC/SOP using available backends."""
    def __init__(self, cfg: AgentConfig):
        self.cfg = cfg

    def generate_sop(self, pdf_path: str) -> str:
        # Extract PDF text
        content = extract_pdf_text(pdf_path)
        if not content or content.startswith("(unable"):
            return "Failed to extract PDF text."

        # Generate TOC first
        toc = generate_toc_from_text(content)

        # Create a combined prompt for SOP generation
        prompt = f"Generate a structured Standard Operating Procedure (SOP) for the following content. Include a TOC and step-by-step procedures.\n\nTOC:\n{toc}\n\nContent:\n{content}"

        # Try Google Generative API patterns first (import lazily)
        try:
            try:
                import google.genai as _genai
            except Exception:
                try:
                    import google.generativeai as _genai
                except Exception:
                    _genai = None

            if _genai is not None:
                api_key = os.getenv("GOOGLE_API_KEY")
                if api_key:
                    try:
                        configure_fn = getattr(_genai, "configure", None)
                        if callable(configure_fn):
                            configure_fn(api_key=api_key)
                        else:
                            setattr(_genai, "api_key", api_key)
                    except Exception:
                        pass

                try:
                    resp = _genai.chat.completions.create( # pyright: ignore[reportAttributeAccessIssue]
                        model=self.cfg.model_name,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=self.cfg.temperature,
                        max_output_tokens=2048,
                    )
                    try:
                        return resp.choices[0].message.content[0].text
                    except Exception:
                        return str(resp)
                except Exception:
                    try:
                        resp2 = _genai.generate_text(model=self.cfg.model_name, prompt=prompt, max_output_tokens=2048) # pyright: ignore[reportAttributeAccessIssue]
                        return getattr(resp2, "text", str(resp2))
                    except Exception:
                        pass
        except Exception:
            pass

        # Last resort: return prompt and TOC
        return f"TOC:\n{toc}\n\nPrompt:\n{prompt}"
