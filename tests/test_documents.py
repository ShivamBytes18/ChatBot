import io

import pytest
from docx import Document as Docx

from services.documents import IngestError, extract_text

MINIMAL_PDF = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 100]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj<</Length 44>>stream
BT /F1 12 Tf 20 50 Td (Hello PDF world) Tj ET
endstream
endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
trailer<</Root 1 0 R/Size 6>>
startxref
0
%%EOF"""


def test_extract_txt_md_docx_pdf():
    assert "hello" in extract_text("a.txt", b"hello")
    assert "# T" in extract_text("a.md", b"# T")
    buf = io.BytesIO()
    d = Docx()
    d.add_paragraph("Paragraph one")
    d.save(buf)
    assert "Paragraph one" in extract_text("a.docx", buf.getvalue())
    assert "Hello PDF world" in extract_text("a.pdf", MINIMAL_PDF)


def test_rejects_unknown_type():
    with pytest.raises(IngestError):
        extract_text("virus.exe", b"x")


def test_ingest_list_replace_and_delete(svc, make_user):
    u = make_user("alice")
    long_text = " ".join(f"token{i}" for i in range(1300)) + "."
    info = svc.documents.ingest_file(u, "notes.txt", long_text.encode())
    assert info["chunks"] >= 3 and svc.store.kb.count() == info["chunks"]
    assert [d["filename"] for d in svc.documents.list_documents(u)] == ["notes.txt"]

    svc.documents.ingest_file(u, "notes.txt", b"replacement text about chromadb")  # same name -> replaced
    assert len(svc.documents.list_documents(u)) == 1 and svc.store.kb.count() == 1

    doc_id = svc.documents.list_documents(u)[0]["id"]
    assert svc.documents.delete_document(u, doc_id)
    assert svc.store.kb.count() == 0 and svc.documents.list_documents(u) == []


def test_cannot_delete_another_users_document(svc, make_user):
    a, b = make_user("alice"), make_user("bob")
    svc.documents.ingest_file(a, "a.txt", b"alice content")
    doc_id = svc.documents.list_documents(a)[0]["id"]
    assert svc.documents.delete_document(b, doc_id) is False
    assert svc.store.kb.count() == 1


def test_empty_document_is_rejected(svc, make_user):
    with pytest.raises(IngestError):
        svc.documents.ingest_file(make_user("alice"), "empty.txt", b"   ")
