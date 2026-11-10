from pathlib import Path
import extract
SAMPLE = Path(__file__).parent / "fixtures" / "sample.pdf"

def test_extract_pages_reads_real_pdf_with_page_numbers():
    pages = extract.extract_pages(SAMPLE.read_bytes())
    assert [number for number, _ in pages] == [1, 2] 
    assert "coursework" in pages[0][1]                 
    assert "late submissions" in pages[1][1]            

def test_compute_hash_is_stable_and_detects_changes():
    assert extract.compute_hash(b"abc") == extract.compute_hash(b"abc")  #same in same out
    assert extract.compute_hash(b"abc") != extract.compute_hash(b"abd")  