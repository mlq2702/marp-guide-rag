import httpx
from html.parser import HTMLParser
from urllib.parse import urljoin

MARP_URL = "https://www.lancaster.ac.uk/academic-standards-and-quality/regulations-and-policies/manual-of-academic-regulations-and-procedures/"


class PDFParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attributes = dict(attrs)
            href = attributes.get("href", "")

            if ".pdf" in href.lower():
                full_url = urljoin(MARP_URL, href)

                if full_url not in self.links:
                    self.links.append(full_url)


def discover_pdfs():
    response = httpx.get(
        MARP_URL,
        timeout=20,
        follow_redirects=True
    )
    response.raise_for_status()

    parser = PDFParser()
    parser.feed(response.text)

    return parser.links
