# EVENT SCHEMAS
All events are published through the RabbitMQ topic exchange `marp.events`.

| Event | Routing Key | Queue |
|---|---|---|
| DocumentDiscoveryRequested | `discovery.requested` | `ingestion.discovery` |
| DocumentDiscovered | `document.discovered` | `extraction.documents` |
| DocumentExtracted | `document.extracted` | `indexing.documents` |
| ChunksIndexed | `chunks.indexed` | `indexing.completed` |
| DocumentExtractionFailed | `document.extraction.failed` | `ingestion.extraction.failed` |

## DocumentDiscoveryRequested

Publisher: Ingestion API

Consumer: Ingestion worker

Purpose: Queue document discovery requests so they can be processed when the Ingestion worker is available.

Example event:

```json
{
  "eventType": "DocumentDiscoveryRequested",
  "eventId": "evt-005",
  "timestamp": "...",
  "source": "ingestion",
  "version": 1,
  "payload": {
    "job_id": "..."
  }
}
```

Notes:
This event replaces the previous FastAPI background task. Successful jobs are acknowledged, failed jobs are requeued for retry and invalid messages are rejected.

## DocumentDiscovered

Publisher: Ingestion

Consumer: Extraction

Purpose: Notify Extraction that a PDF source needs to be checked and processed.

Example event:

```json
{
  "eventType": "DocumentDiscovered",
  "eventId": "evt-001",
  "timestamp": "...",
  "source": "ingestion",
  "version": 1,
  "payload": {
    "document_id": "...",
    "title": "Academic Appeals",
    "url": "..."
  }
}
```


## DocumentExtracted

Publisher: Extraction

Consumer: Indexing

Purpose: Notify Indexing that a document has been successfully extracted and its content is available through the Extraction REST API.

Example event:

```json
{
  "eventType": "DocumentExtracted",
  "eventId": "evt-002",
  "timestamp": "...",
  "source": "extraction",
  "version": 1,
  "payload": {
    "document_id": "...",
    "content_hash": "...",
    "title": "Academic Appeals"
  }
}
```


## ChunksIndexed

Publisher: Indexing

Consumer: None (currently).

Purpose: Notify that a document version has been successfully indexed and its chunks are available for retrieval.

Example event:

```json
{
  "eventType": "ChunksIndexed",
  "eventId": "evt-003",
  "timestamp": "...",
  "source": "indexing",
  "version": 1,
  "payload": {
    "document_id": "...",
    "content_hash": "...",
    "chunk_count": 42
  }
}
```

Notes:
The event is published after successful indexing and routed to the indexing.completed queue. No service currently consumes this event; it is available for future integration.

## DocumentExtractionFailed

Publisher: Extraction

Consumer: Ingestion

Routing key: `document.extraction.failed`

Purpose: Notify Ingestion when a document permanently fails extraction after the retry limit has been reached, allowing its status to be updated.

Example event:
```json

{
  "eventType": "DocumentExtractionFailed",
  "eventId": "evt-004",
  "timestamp": "...",
  "source": "extraction",
  "version": 1,
  "payload": {
    "document_id": "..."
  }
}
```
Notes:
-  The event is published after the initial extraction attempt and one retry have failed. Ingestion consumes the event through the `ingestion.extraction.failed` queue and updates the corresponding document status to `extraction_failed`.
- Publisher confirmations ensure that the failure event has been successfully published before the original message is acknowledged. If publishing fails, the original message is requeued.