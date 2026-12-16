import requests
from collections import Counter

documents = requests.get(
    "http://127.0.0.1:8004/documents",
    timeout=30
).json()["documents"]

expected = {d["document_id"] for d in documents}

counts = Counter()
offset = None

while True:
    body = {
        "limit": 100,
        "with_payload": True,
        "with_vector": False
    }

    if offset is not None:
        body["offset"] = offset

    response = requests.post(
        "http://127.0.0.1:6333/collections/marp_chunks_v2/points/scroll",
        json=body,
        timeout=30
    )

    response.raise_for_status()
    result = response.json()["result"]

    for point in result["points"]:
        counts[point["payload"]["document_id"]] += 1

    offset = result["next_page_offset"]

    if offset is None:
        break

print("Discovered documents:", len(expected))
print("Indexed documents:", len(counts))
print("Total chunks:", sum(counts.values()))
print("Missing documents:", expected - set(counts))
print("Unexpected documents:", set(counts) - expected)

assert expected == set(counts)

print("DOCUMENT COMPLETENESS CHECK PASSED")