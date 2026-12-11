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