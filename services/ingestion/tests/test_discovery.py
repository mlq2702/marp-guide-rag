from discovery import PDFParser, MARP_URL
from urllib.parse import urljoin


def test_pdf_discovery():
    parser = PDFParser()

    parser.feed("""
        <a href="regulations.pdf">Academic Regulations</a>
        <a href="contact.html">Contact</a>
    """)

    assert len(parser.documents) == 1
    assert parser.documents[0]["title"] == "Academic Regulations"
    assert parser.documents[0]["url"] == urljoin(
        MARP_URL, "regulations.pdf"
    )


def test_duplicate_pdfs():
    parser = PDFParser()

    parser.feed("""
        <a href="regulations.pdf">Regulations</a>
        <a href="regulations.pdf">Regulations</a>
    """)

    assert len(parser.documents) == 1


def test_no_pdfs():
    parser = PDFParser()

    parser.feed("""
        <a href="contact.html">Contact</a>
    """)

    assert len(parser.documents) == 0