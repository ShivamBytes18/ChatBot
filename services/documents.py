"""Document ingestion: extract text -> chunk (500/50) -> embed (384-d) -> ChromaDB + MySQL record."""
import io
import os

import config
from database import SessionLocal
from models import Document, new_id
from services.chunking import chunk_text, count_tokens


class IngestError(ValueError):
    pass


def extract_text(filename: str, data: bytes) -> str:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in config.ALLOWED_EXTENSIONS:
        raise IngestError(f"Unsupported file type '{ext}'. Allowed: {', '.join(config.ALLOWED_EXTENSIONS)}")

    if ext in (".txt", ".md"):
        return data.decode("utf-8", errors="replace")

    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise IngestError("This PDF is password protected.")
        return "\n\n".join((page.extract_text() or "") for page in reader.pages)

    from docx import Document as DocxDocument  # .docx

    doc = DocxDocument(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text.strip() for cell in row.cells))
    return "\n\n".join(parts)


def index_chunks(store, embedder, user_id, doc_id, filename, chunks):
    """Embed chunks (384-d) and write them to the ChromaDB knowledge-base collection."""
    vectors = embedder.embed_documents(chunks)
    store.kb.add(
        ids=[f"{doc_id}:{i}" for i in range(len(chunks))],
        documents=chunks,
        embeddings=vectors,
        metadatas=[
            {"user_id": user_id, "doc_id": doc_id, "filename": filename,
             "chunk_index": i, "tokens": count_tokens(c)}
            for i, c in enumerate(chunks)
        ],
    )


class DocumentService:
    def __init__(self, store, embedder, retriever):
        self.store, self.embedder, self.retriever = store, embedder, retriever

    # -- ingestion -------------------------------------------------------------
    def ingest_text(self, user_id, filename, text, size_bytes=0):
        """Chunk + embed + store already-extracted text. Replaces a same-named document."""
        chunks = chunk_text(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)
        if not chunks:
            raise IngestError(
                f"No readable text found in '{filename}' (scanned PDFs need OCR first)."
            )

        for old in self.list_documents(user_id):
            if old["filename"] == filename:
                self.delete_document(user_id, old["id"])

        doc_id = new_id()
        index_chunks(self.store, self.embedder, user_id, doc_id, filename, chunks)

        total_tokens = sum(count_tokens(c) for c in chunks)
        db = SessionLocal()
        try:
            db.add(Document(
                id=doc_id, user_id=user_id, filename=filename,
                file_type=os.path.splitext(filename)[1].lower().lstrip("."),
                size_bytes=size_bytes, num_chunks=len(chunks), num_tokens=total_tokens,
            ))
            db.commit()
        except Exception:
            db.rollback()
            self.store.kb.delete(where={"doc_id": doc_id})
            raise
        finally:
            db.close()

        self.retriever.invalidate(user_id)
        return {"id": doc_id, "filename": filename, "chunks": len(chunks), "tokens": total_tokens}

    def ingest_file(self, user_id, filename, data: bytes):
        if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
            raise IngestError(f"'{filename}' is larger than {config.MAX_UPLOAD_MB} MB.")
        return self.ingest_text(user_id, filename, extract_text(filename, data), len(data))

    # -- management --------------------------------------------------------------
    def list_documents(self, user_id):
        db = SessionLocal()
        try:
            rows = db.query(Document).filter_by(user_id=user_id).order_by(Document.created_at.desc()).all()
            return [
                {"id": d.id, "filename": d.filename, "chunks": d.num_chunks,
                 "tokens": d.num_tokens, "size_bytes": d.size_bytes}
                for d in rows
            ]
        finally:
            db.close()

    def delete_document(self, user_id, doc_id):
        db = SessionLocal()
        try:
            doc = db.query(Document).filter_by(id=doc_id, user_id=user_id).first()
            if not doc:
                return False
            self.store.kb.delete(where={"$and": [{"user_id": user_id}, {"doc_id": doc_id}]})
            db.delete(doc)
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        self.retriever.invalidate(user_id)
        return True
