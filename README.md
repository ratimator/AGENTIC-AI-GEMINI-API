# SOP Generator (Agentic AI)

Lightweight Streamlit app to generate Standard Operating Procedures (SOPs) from PDFs using local extraction and optional LLM backends.

Features
- Upload PDF and extract text (PyPDF2 / PyMuPDF)
- Generate Table of Contents (TOC) via Google GenAI or Anthropic (guarded)
- Generate detailed SOP content from TOC
- Render and download a merged PDF with updated TOC page numbers

Quick setup

1. Create a virtual environment and install requirements:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. (Optional) To use Google's GenAI backend, install `google-genai` and set `GOOGLE_API_KEY` in `config/apikey.txt` or your environment.

```bash
pip install google-genai
export GOOGLE_API_KEY="your_api_key"
```

Run the app

```bash
streamlit run SOP_Generator/app.py
```

Notes
- The code prefers `google.genai` (new package) and falls back to `google.generativeai` when unavailable.
- Anthropic support is optional and only used if the `anthropic` package is installed.
- Uploaded PDFs are saved to `temp_files/` and not deleted automatically.

Dev
- Add optional dev packages to `requirements.txt` to silence static analysis warnings: `google-genai`, `anthropic`.
# Commands used for Project Setup and Environment Creation Using UV
uv init
uv venv
.venv\Scripts\activate
uv add streamlit
uv add google-generativeai
uv add phidata
uv add duckduckgo-search
uv pip freeze > requirements.txt

