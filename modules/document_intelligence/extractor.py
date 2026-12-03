import csv
import io
from pathlib import Path


SUPPORTED_EXTENSIONS = {"pdf", "docx", "pptx", "txt", "csv", "jpg", "jpeg", "png"}


def extract_text_from_file(file_path: str, ext: str) -> tuple[str, str]:
    """Extract readable text from an uploaded document.

    Returns (extracted_text, status_label).
    """
    ext = ext.lower().lstrip(".")
    path = Path(file_path)

    if ext in {"txt"}:
        try:
            text = path.read_text(encoding="utf-8", errors="replace").strip()
            return text, "ready" if text else "empty"
        except Exception as exc:
            return f"Could not read text file: {exc}", "error"

    if ext == "csv":
        try:
            raw = path.read_text(encoding="utf-8", errors="replace")
            reader = csv.reader(io.StringIO(raw))
            rows = []
            for idx, row in enumerate(reader):
                if idx >= 200:
                    rows.append("... (truncated after 200 rows)")
                    break
                rows.append(" | ".join(row))
            text = "\n".join(rows).strip()
            return text, "ready" if text else "empty"
        except Exception as exc:
            return f"Could not parse CSV file: {exc}", "error"

    if ext == "pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            pages = []
            for i, page in enumerate(reader.pages):
                content = (page.extract_text() or "").strip()
                if content:
                    pages.append(f"[Page {i + 1}]\n{content}")
            text = "\n\n".join(pages).strip()
            if not text:
                return "No selectable text found in this PDF (it may be scanned).", "no_text"
            return text, "ready"
        except Exception as exc:
            return f"Could not parse PDF: {exc}", "error"

    if ext == "docx":
        try:
            from docx import Document

            doc = Document(str(path))
            parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        parts.append(" | ".join(cells))
            text = "\n\n".join(parts).strip()
            return text, "ready" if text else "empty"
        except Exception as exc:
            return f"Could not parse DOCX: {exc}", "error"

    if ext == "pptx":
        try:
            from pptx import Presentation

            prs = Presentation(str(path))
            slides_text = []
            for idx, slide in enumerate(prs.slides, start=1):
                items = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        items.append(shape.text.strip())
                if items:
                    slides_text.append(f"[Slide {idx}]\n" + "\n".join(items))
            text = "\n\n".join(slides_text).strip()
            return text, "ready" if text else "empty"
        except Exception as exc:
            return f"Could not parse PPTX: {exc}", "error"

    if ext in {"jpg", "jpeg", "png"}:
        return (
            "Image uploaded successfully. Visual OCR/captioning requires a configured Gemini API key.",
            "image_only",
        )

    return "Unsupported file format.", "unsupported"
