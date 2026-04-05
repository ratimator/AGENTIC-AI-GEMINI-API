from pathlib import Path


def extract_pdf_text(path: str) -> str:
    """Extract text from a PDF using PyPDF2 or PyMuPDF as fallback.
    Returns a placeholder string on failure.
    """
    p = Path(path)
    if not p.exists():
        print(f"File not found: {path}")
        return "(file not found)"
    # try:
    #     from PyPDF2 import PdfReader
    #     reader = PdfReader(str(p))
    #     texts = []
    #     for page in reader.pages:
    #         try:
    #             texts.append(page.extract_text() or "")
    #         except Exception:
    #             print(f"Error occurred while extracting text from page in {path}")
    #             continue
    #     return "\n\n".join(texts)
    # except Exception:
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(p.as_posix())
        text = []
        for page in doc:
            text.append(page.get_text())
            print(f"Extracted text from page {page.number} of {path}")
        return "\n\n".join(text)
    except Exception:
        print(f"Failed to extract PDF content from {path} using both PyPDF2 and PyMuPDF.")
        return "(unable to extract PDF content on this system)"
