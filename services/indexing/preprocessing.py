import re
from collections import Counter
from math import ceil


MARP_HEADER = re.compile(r"MARP\s+\d{4}[-–]\d{2,4}", re.IGNORECASE)
VERSION_FOOTER = re.compile(r"Version\s+\d+(?:\.\d+)+\s+\d+", re.IGNORECASE)


def normalise_line(line):
    return " ".join(line.split()).casefold()


def clean_document(document):
    pages = document["pages"]
    title = normalise_line(document["title"])

    # Exclude the cover page and empty pages
    page_lines = [
        page["text"].strip().splitlines()
        for page in pages[1:]
        if page["text"].strip()
    ]

    required = max(3, ceil(len(page_lines) * 0.6))

    header_counts = Counter()
    footer_count = 0

    # Identify recurring headers and footers
    for lines in page_lines:
        header_counts.update({
            normalise_line(line)
            for line in lines[:2]
        })

        if VERSION_FOOTER.fullmatch(lines[-1].strip()):
            footer_count += 1

    recurring_headers = {
        line
        for line, count in header_counts.items()
        if count >= required
        and (line == title or MARP_HEADER.fullmatch(line))
    }

    cleaned_pages = []

    for index, page in enumerate(pages):
        if index == 0:
            cleaned_pages.append(dict(page))
            continue

        lines = page["text"].strip().splitlines()

        # Only remove recurring lines from the beginning
        removed = 0

        while (
            lines
            and removed < 2
            and normalise_line(lines[0]) in recurring_headers
        ):
            lines.pop(0)
            removed += 1

        # Remove the footer only if it is recurrent
        if (
            lines
            and footer_count >= required
            and VERSION_FOOTER.fullmatch(lines[-1].strip())
        ):
            lines.pop()

        cleaned_pages.append({
            **page,
            "text": "\n".join(lines)
        })

    return {
        **document,
        "pages": cleaned_pages
    }

def is_conventional_cover(page, title):
    if page["page_number"] != 1:
        return False

    lines = [
        " ".join(line.split())
        for line in page["text"].splitlines()
        if line.strip()
    ]

    #some documents also contain a header on their cover page
    if (
        len(lines) >= 2
        and MARP_HEADER.fullmatch(lines[0])
        and normalise_line(lines[1]) == normalise_line(title)
    ):
        lines = lines[2:]

    if len(lines) < 6:
        return False

    #checsk whether the page follows the standard MARP cover format
    if not (
        lines[0] == "MANUAL OF ACADEMIC REGULATIONS"
        and re.fullmatch(
            r"AND PROCEDURES(?: \d{4}[-–]\d{2,4})?",
            lines[1]
        )
        and lines[2].isupper()
        and re.fullmatch(
            r"\(APPLICABLE FROM [A-Z]+ \d{4}\)",
            lines[3]
        )
        and lines[4] == "Academic Quality, Standards and Conduct"
        and lines[5] == "Student and Education Services"
    ):
        return False

    #only allow administrative information after the cover text
    return all(
        MARP_HEADER.fullmatch(line)
        or VERSION_FOOTER.fullmatch(line)
        or re.fullmatch(
            r"(?:Applicable from|Planned Review Date): [A-Za-z]+ \d{4}",
            line
        )
        for line in lines[6:]
    )


def remove_cover_page(document):
    #Exclude conventional covers from indexing without modifying the original document or its page references
    return {
        **document,
        "pages": [
            page for page in document["pages"]
            if not is_conventional_cover(page, document["title"])
        ]
    }
