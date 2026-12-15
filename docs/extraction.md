
The extraction service takes the PDFs that is found by Ingestion, reads the texts out of them page by page and stores that text so indexing can use it later. It also keeps old versions--if the PDF happens to change on the website we save the new version next to the old one instead of overwriting it. this service does not chunk or clean the text. It stores it exactly as extracted. Chunking is the Indexing service's job 

When Ingestion finds a document, it sends a `DocumentDiscovered` event to the queue (`extraction.documents`). the PDF is then downloaded from the URL in the event and computes a SHA-256 hash of the file. That hash is basically a fingerprint of the content. If we already have a document with the same ID and the same hash nothing has changed and we stop there. This also means that if RabbitMQ delivers the same message twice, nothing bad happens.If the PDF is new or changed, we extract the text with pdfplumber, save every page in SQLite, and publish a DocumentExtracted event with the document ID, the hash and the title.

- the event doesnt contain the text itself. Indexing fetches it from our REST endpoint, as decided in [ADR-002](decisions/ADR-002-extraction-indexing-communication.md). The code for this is in [`handler.py`](../services/extraction/handler.py),and the duplicate message handling is why we use RabbitMQ ack
- the field names must match [`event-schemas.md`](event-schemas.md) exactly (for example `document_id` with an underscore), otherwise the other services can't read our events. The RabbitMQ names (exchange `marp.events`, queue `extraction.documents`, routing keys `document.discovered` and `document.extracted`) come from [`infra/rabbitmq/definitions.json`](../infra/rabbitmq/definitions.json).

- `GET /documents/{document_id}/contents/{content_hash}/pages` returns the title, URL and all pages of one version, or a 404 if we don't know it. GET /health returns the service status and service name in JSON format: {"status": "ok", "service": "extraction-service"}. Docker uses this endpoint to check whether the service is healthy.

- the request and response shapes are shown in [`api-contracts.md`](api-contracts.md) If we change an endpoint, that file has to change too. The code is in [`main.py`](../services/extraction/main.py)

- SQLite lives in one file (`data/extraction.db`) 
    - It has two tables: `document_versions` (one row per version) and `pages` (one row per page). A version is identified by the document ID plus the content hash. Page numbers start at 1 and match the PDF page. We store the text as extracted, including the page header that repeats on every page

    -  only this service reads and writes the database. Other services go through the REST API. Why SQLite and not PostgreSQL or JSON files is explained in [ADR-004](decisions/ADR-004-extraction-data-storage.md). The tables are created in [`db.py`](../services/extraction/db.py)

- If RabbitMQ isn't reachable, the service waits 5 seconds and tries again and if a message fails, for example because the download doesn't work, it goes back to the queue once. If processing a DocumentDiscovered event fails again, Extraction publishes DocumentExtractionFailed and acknowledges the original message. If publishing the failure event also fails, the original message is requeued.
- one known weak spot is if the service crashes after saving a version but before publishing `DocumentExtracted`, that event won't be sent again, because the retried message finds the version already stored. A "published" flag per version would fix it, but we haven't built that. The retry logic is in [`consumer.py`](../services/extraction/consumer.py).

- To run the tests go to `services/extraction`, create a virtual environment, run `pip install -r requirements.txt`, then `pytest -v`. The tests are in [`services/extraction/tests/`](../services/extraction/tests/).

- The technologies used listed in [`tech-stack.md`](tech-stack.md).