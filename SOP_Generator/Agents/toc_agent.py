import os
from typing import Optional

try:
    import google.genai as genai
except Exception:
    try:
        import google.generativeai as genai
    except Exception:
        genai = None


anthropic = None


def heuristic_toc(text: str, max_sections: int = 20) -> str:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    headings = []
    for i, line in enumerate(lines):
        if len(line) < 80 and (line.istitle() or line.endswith(":") or line.isupper()):
            headings.append((i, line.rstrip(':')))
        if len(headings) >= max_sections:
            break

    if not headings:
        paras = [p for p in text.split('\n\n') if p.strip()][:10]
        toc_lines = [f"{i+1}. {paras[i][:60].strip().split('\n')[0]}..." for i in range(len(paras))]
        return "\n".join(toc_lines)

    toc = []
    for idx, (line_no, title) in enumerate(headings):
        toc.append(f"{idx+1}. {title}")
    return "\n".join(toc)


def generate_toc_from_text(content: str) -> str:
    """Generate a TOC preferring Google Generative API, then Anthropic, then heuristic."""
    prompt = f"""Analyze the following SOP (Standard Operating Procedure) content and generate a well-structured table of contents.\n\nSOP Content:\n{content}\n\nPlease generate a table of contents with:\n1. Main sections and subsections\n2. Logical hierarchy using numbering\n3. Brief descriptive titles for each section\n4. Page numbers (estimate based on content length)\n\nFormat the output as a professional TOC."""

    # Try Google Generative API
    if genai is not None:
        try:
            api_key = os.getenv("GOOGLE_API_KEY")
            if api_key:
                try:
                    if hasattr(genai, "configure"):
                        genai.configure(api_key=api_key) # type: ignore
                    else:
                        setattr(genai, "api_key", api_key)
                except Exception:
                    pass

            try:
                resp = genai.chat.completions.create( # type: ignore
                    model="gemini-1.0",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.2,
                    max_output_tokens=1024,
                )
                try:
                    return resp.choices[0].message.content[0].text
                except Exception:
                    try:
                        return resp.choices[0].message
                    except Exception:
                        return str(resp)
            except Exception:
                try:
                    resp2 = genai.generate_text(model="gemini-1.0", prompt=prompt, max_output_tokens=1024) # type: ignore
                    return getattr(resp2, "text", str(resp2))
                except Exception:
                    pass
        except Exception:
            pass

    # Try Anthropic
    if anthropic is not None:
        try:
            client = anthropic.Anthropic()
            message = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            if hasattr(message, "content"):
                try:
                    return message.content[0].text
                except Exception:
                    return str(message.content)
            return str(message)
        except Exception:
            pass

    return heuristic_toc(content)
