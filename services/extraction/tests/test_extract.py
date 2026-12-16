from pathlib import Path
import extract
import io
import pdfplumber
SAMPLE = Path(__file__).parent / "fixtures" / "sample.pdf"

def test_extract_pages_reads_real_pdf_with_page_numbers():
    pages = extract.extract_pages(SAMPLE.read_bytes())
    assert [number for number, _ in pages] == [1, 2] 
    assert "coursework" in pages[0][1]                 
    assert "late submissions" in pages[1][1]            

def test_compute_hash_is_stable_and_detects_changes():
    assert extract.compute_hash(b"abc") == extract.compute_hash(b"abc")  #same in same out
    assert extract.compute_hash(b"abc") != extract.compute_hash(b"abd")  

def test_extract_pages_rejects_empty_pdf():
    import pytest

    with pytest.raises(Exception):
        extract.extract_pages(b"")

def test_extract_pages_rejects_invalid_pdf():
    import pytest

    with pytest.raises(Exception):
        extract.extract_pages(b"this is not a PDF")

def test_download_pdf_raises_on_http_error(monkeypatch):
    import httpx
    import pytest

    def fake_get(*args, **kwargs):
        request = httpx.Request("GET", "https://example.com/file.pdf")
        response = httpx.Response(404, request=request)
        return response

    monkeypatch.setattr(httpx, "get", fake_get)

    with pytest.raises(httpx.HTTPStatusError):
        extract.download_pdf("https://example.com/file.pdf")

def test_blank_page_returns_empty_text(monkeypatch):

    class BlankPage:
        def extract_text(self):
            return None

    class FakePDF:
        pages = [BlankPage()]

        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

    monkeypatch.setattr(extract.pdfplumber, "open", lambda _: FakePDF())

    result = extract.extract_pages(b"fake pdf")

    assert result == [(1, "")]