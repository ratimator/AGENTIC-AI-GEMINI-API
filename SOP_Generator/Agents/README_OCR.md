Setup and usage for OCR agent (Google GenAI)

Prerequisites
- Install Python deps (preferably in a virtualenv):

```bash
pip install -r requirements.txt
pip install google-genai pdf2image pillow python-dotenv
```

- Provide credentials:
  - Option A: Set `GOOGLE_API_KEY` in a `.env` file at the repository root.
  - Option B: Use a service account and set `GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json`.

Poppler (required by `pdf2image` on Windows)

On Windows, `pdf2image` needs Poppler. Install it and add the `bin` folder to your PATH, or set `POPPLER_PATH` in your `.env`.

- Download Poppler for Windows (e.g. from https://github.com/oschwartz10612/poppler-windows/releases).
- Extract and note the path to the `bin` directory (for example `C:\tools\poppler-23.08.0\Library\bin`).
- Either add that `bin` folder to your system PATH, or create a `.env` at the repo root with:

```text
POPPLER_PATH=C:\tools\poppler-23.08.0\Library\bin
```

If you set `POPPLER_PATH` in `.env`, the runner and agent will pick it up automatically.

Usage

Run the runner to print OCR text:

```bash
python SOP_Generator/Agents/ocr_runner.py /path/to/scanned.pdf
```

Save output to a file:

```bash
python SOP_Generator/Agents/ocr_runner.py /path/to/scanned.pdf --out out.txt
```

Notes
- The runner converts PDF pages to PNG images and sends them to the `vision-text-bison` model via `google-genai`.
- Adjust `dpi` in `ocr_agent.py` if OCR quality needs tuning.
