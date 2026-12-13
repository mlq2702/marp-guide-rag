import re


NO_SOURCE_ANSWER = (
    "I couldn't find sufficient evidence in the MARP sources "
    "to answer this question."
)


def validate_citations(answer, chunks):
    if not isinstance(answer, str) or not answer.strip():
        return None

    if answer.strip() == "NO_SOURCE_FOUND":
        return None

    #finds references provided by the LLM
    pattern = r"\[([^\[\]]*)\]"
    references = re.findall(pattern, answer)

    available_sources = {
        str(i): chunk["metadata"]
        for i, chunk in enumerate(chunks, start=1)
    }

    #rejects answers with missing or fabricated references
    if not references or any(
        reference not in available_sources
        for reference in references
    ):
        return None

    citations = []
    citation_numbers = {}
    reference_mapping = {}

    for reference in references:
        metadata = available_sources[reference]

        #identifies duplicate citations from the same source page
        key = (
            metadata["title"],
            metadata["page_number"],
            metadata["url"]
        )

        if key not in citation_numbers:
            citations.append({
                "title": metadata["title"],
                "page_number": metadata["page_number"],
                "url": metadata["url"]
            })

            citation_numbers[key] = len(citations)

        reference_mapping[reference] = citation_numbers[key]

    #keep inline references consistent with the final citation list
    answer = re.sub(
        pattern,
        lambda match: f"[{reference_mapping[match.group(1)]}]",
        answer
    )

    return answer, citations
