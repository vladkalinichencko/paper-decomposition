"""PDF -> plain text (+ page images could come later)."""
import fitz

def pdf_to_text(path: str, max_chars: int = 220_000) -> str:
    doc = fitz.open(path)
    parts = []
    for page in doc:
        parts.append(page.get_text("text"))
    text = "\n".join(parts)
    return text[:max_chars]
