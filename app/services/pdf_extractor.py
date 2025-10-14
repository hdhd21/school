from typing import List
from pypdf import PdfReader


def extract_text_from_pdf(path: str) -> str:
    try:
        reader = PdfReader(path)
        texts: List[str] = []
        for page in reader.pages:
            try:
                texts.append(page.extract_text() or "")
            except Exception:
                continue
        return "\n".join(texts).strip()
    except Exception:
        return ""
