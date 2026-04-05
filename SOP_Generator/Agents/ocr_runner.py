import argparse
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from ocr_agent import ocr_pdf_with_genai


def main():
    p = argparse.ArgumentParser(description="Run OCR on scanned PDF using Google GenAI")
    p.add_argument("pdf", help="Path to PDF file")
    p.add_argument("--out", help="Path to output text file (optional)")
    args = p.parse_args()

    pdf_path = Path(args.pdf)
    if not pdf_path.exists():
        print(f"PDF not found: {pdf_path}")
        return

    text = ocr_pdf_with_genai(str(pdf_path))
    if args.out:
        outp = Path(args.out)
        outp.write_text(text, encoding="utf-8")
        print(f"Wrote OCR output to {outp}")
    else:
        print(text)


if __name__ == '__main__':
    main()
