from pydantic import BaseModel
from typing import Optional
import os

from .pdf_agent import extract_pdf_text


class ContentAgentConfig(BaseModel):
    model_name: str = "gemini-1.0"
    temperature: float = 0.2


class ContentAgent:
    """Generates SOP content sections given a TOC and a PDF path."""
    def __init__(self, cfg: Optional[ContentAgentConfig] = None):
        self.cfg = cfg or ContentAgentConfig()

    def generate_from_toc(self, toc: str, pdf_path: Optional[str] = None) -> str:
        """Generate detailed SOP content using the TOC and optional PDF text.
        Falls back to returning the composed prompt if no LLM client is available.
        """
        pdf_text = ""
        if pdf_path:
            pdf_text = extract_pdf_text(pdf_path)

        prompt = (
            "Using the Table of Contents below, expand each entry into a clear, professional "
            "Standard Operating Procedure section. For procedural steps, list them as numbered bullets. "
            "When appropriate, refer to details from the provided PDF text. Keep the tone formal and concise.\n\n"
            f"TABLE OF CONTENTS:\n{toc}\n\nPDF TEXT:\n{pdf_text}\n\nPlease output a complete SOP document organized by the TOC entries."
        )

        # Try Google Generative API (lazy import and guarded)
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
                    chat_mod = getattr(_genai, "chat", None)
                    if chat_mod is not None:
                        completions = getattr(chat_mod, "completions", None)
                        if completions is not None:
                            create_fn = getattr(completions, "create", None)
                            if callable(create_fn):
                                resp = create_fn(
                                    model=self.cfg.model_name,
                                    messages=[{"role": "user", "content": prompt}],
                                    temperature=self.cfg.temperature,
                                    max_output_tokens=4096,
                                )
                                try:
                                    return resp.choices[0].message.content[0].text # type: ignore
                                except Exception:
                                    return str(resp)

                    gen_text_fn = getattr(_genai, "generate_text", None)
                    if callable(gen_text_fn):
                        resp2 = gen_text_fn(model=self.cfg.model_name, prompt=prompt, max_output_tokens=4096)
                        return getattr(resp2, "text", str(resp2))
                except Exception:
                    pass
        except Exception:
            pass

        

        # Fallback: return the prompt so the user can manually use it
        return prompt
