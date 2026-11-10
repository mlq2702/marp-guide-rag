import httpx
from html.parser import HTMLParser
from urllib.parse import urljoin

MARP_URL = "https://www.lancaster.ac.uk/academic-standards-and-quality/regulations-and-policies/manual-of-academic-regulations-and-procedures/"


class PDFParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.documents = []
        self.current_pdf_url = None
        self.title_parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attributes = dict(attrs)
            href = attributes.get("href", "")

            if ".pdf" in href.lower():
                full_url = urljoin(MARP_URL, href)

                self.current_pdf_url = full_url
                self.title_parts = []

                if full_url not in self.links:
                    self.links.append(full_url)

    def handle_data(self, data):
        if self.current_pdf_url is not None:
            self.title_parts.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self.current_pdf_url is not None:
            title = " ".join(
                part for part in self.title_parts if part
            )

            if self.current_pdf_url not in [
                document["url"] for document in self.documents
            ]:
                self.documents.append({
                    "title": title,
                    "url": self.current_pdf_url
                })

            self.current_pdf_url = None
            self.title_parts = []


def discover_pdfs():
    response = httpx.get(
        MARP_URL,
        timeout=20,
        follow_redirects=True
    )
    response.raise_for_status()

    parser = PDFParser()
    parser.feed(response.text)

    return parser.documents
