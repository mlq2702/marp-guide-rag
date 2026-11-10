# Does all the extraction service -- doesnt know about rabbitmq or the database eassy and simple to test 
import hashlib
import io
import httpx
import pdfplumber 

def download_pdf(url):
    """Download the PDF at `url` and return its raw bytes."""
  
    response = httpx.get(url, timeout=60, follow_redirects=True)  # give up after 60 seconds instead of hanging forever
    # If the download failed 404 not found, raise an error
    response.raise_for_status()
    return response.content  # file in bytes not a string


def compute_hash(pdf_bytes):
    """Return a fingerprint of the file: same file -> same hash, any change -> different hash."""
    # use the fingerprint to detect whether a pdf changed since last time, which is how the service keeps track of document versions
    return hashlib.sha256(pdf_bytes).hexdigest()  # 64 hex characters


def extract_pages(pdf_bytes):
    """Return [(1, 'text of page 1'), (2, 'text of page 2'), ...]."""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf: 
        return [
            (i + 1, page.extract_text() or "")
            for i, page in enumerate(pdf.pages)  
        ]