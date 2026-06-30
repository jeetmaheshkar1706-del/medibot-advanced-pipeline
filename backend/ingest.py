import hashlib
from pathlib import Path
from typing import Iterable
from pypdf import PdfReader
from qdrant_client import models
from app.config import settings
from app.vector_store import client, ensure_collection, DENSE_NAME, SPARSE_NAME

ACCESS_ROLES = {
    "general": ["doctor", "nurse", "billing_executive", "technician", "admin"],
    "clinical": ["doctor", "admin"],
    "nursing": ["nurse", "doctor", "admin"],
    "billing": ["billing_executive", "admin"],
    "equipment": ["technician", "admin"],
}

CHUNK_TYPES = {"text", "table", "heading", "code"}

def read_pdf(path: Path) -> str:
    try:
        # Prefer Docling if installed.
        from docling.document_converter import DocumentConverter
        result = DocumentConverter().convert(str(path))
        return result.document.export_to_markdown()
    except Exception:
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

def read_document(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        return read_pdf(path)
    return path.read_text(encoding="utf-8")

def split_sections(markdown: str) -> list[tuple[str, str]]:
    sections = []
    current_title = "General"
    current = []
    for line in markdown.splitlines():
        if line.strip().startswith("#"):
            if current:
                sections.append((current_title, "\n".join(current).strip()))
                current = []
            current_title = line.strip("# ").strip() or "Untitled Section"
        else:
            current.append(line)
    if current:
        sections.append((current_title, "\n".join(current).strip()))
    return [(t, body) for t, body in sections if body]

def chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> Iterable[str]:
    text = text.strip()
    if len(text) <= max_chars:
        yield text
        return
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        yield text[start:end]
        if end == len(text):
            break
        start = max(0, end - overlap)

def detect_chunk_type(text: str) -> str:
    if "|" in text and "---" in text:
        return "table"
    if text.strip().startswith("```"):
        return "code"
    return "text"

def stable_id(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest()[:16], 16)

def build_points() -> list[models.PointStruct]:
    points = []
    docs_root = Path("data/documents")
    for collection_dir in docs_root.iterdir():
        if not collection_dir.is_dir():
            continue
        collection = collection_dir.name
        for path in collection_dir.glob("**/*"):
            if path.suffix.lower() not in {".md", ".txt", ".pdf"}:
                continue
            content = read_document(path)
            for section_title, section_body in split_sections(content):
                for chunk in chunk_text(section_body):
                    embedded_text = f"Section: {section_title}\n\n{chunk}"
                    payload = {
                        "text": embedded_text,
                        "source_document": path.name,
                        "collection": collection,
                        "access_roles": ACCESS_ROLES[collection],
                        "section_title": section_title,
                        "chunk_type": detect_chunk_type(chunk),
                    }
                    points.append(models.PointStruct(
                        id=stable_id(f"{path}:{section_title}:{chunk}"),
                        vector={
                            DENSE_NAME: models.Document(text=embedded_text, model=settings.embedding_model),
                            SPARSE_NAME: models.Document(text=embedded_text, model=settings.sparse_model),
                        },
                        payload=payload,
                    ))
    return points

if __name__ == "__main__":
    print("Recreating Qdrant collection...")
    ensure_collection(vector_size=384)
    points = build_points()
    print(f"Uploading {len(points)} chunks...")
    client().upload_points(collection_name=settings.qdrant_collection, points=points, batch_size=32)
    print("Done.")
