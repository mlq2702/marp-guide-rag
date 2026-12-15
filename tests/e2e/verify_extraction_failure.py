import time
from uuid import uuid4

from storage import (
    save_discovered_document,
    get_unpublished_events,
    mark_document_published,
    list_documents
)
from publisher import publish_event

title = "E2E Synthetic Failure Test"
url = f"http://extraction:8000/missing-{uuid4().hex}.pdf"

result = save_discovered_document(title, url)
document_id = result["document_id"]

event = next(
    event for event in get_unpublished_events()
    if event["payload"]["document_id"] == document_id
)

publish_event(event)
mark_document_published(document_id)

print("Test document:", document_id)
print("DocumentDiscovered published")

for attempt in range(30):
    document = next(
        d for d in list_documents()
        if d["document_id"] == document_id
    )

    print("Current status:", document["status"])

    if document["status"] == "extraction_failed":
        break

    time.sleep(1)
else:
    raise AssertionError("Extraction failure was not recorded")

print("EXTRACTION FAILURE E2E PASSED")