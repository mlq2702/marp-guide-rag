# MARP-Guide Architecture Overview

MARP-Guide uses five Python microservices supported by RabbitMQ for event-driven communication and Qdrant for vector storage and retrieval.

The system includes an Nginx-based web frontend, user authentication integrated within Chat, and hybrid search combining dense and lexical retrieval.

The complete system runs across nine Docker containers.

## Architecture Diagram

```mermaid
flowchart LR
    MQ["RabbitMQ"]

    ING["Ingestion<br/>API + Worker<br/>SQLite"]
    EXT["Extraction<br/>SQLite"]
    IDX["Indexing"]

    UI["Frontend<br/>Web UI + Nginx"]
    CHAT["Chat<br/>Authentication + SQLite"]
    RET["Retrieval<br/>Dense + BM25"]

    QDRANT[("Qdrant")]
    LLM["OpenRouter LLM"]

    MQ <-.-> ING
    MQ <-.-> EXT
    MQ <-.-> IDX

    IDX -->|"GET document pages"| EXT
    IDX -->|"Store chunks and embeddings"| QDRANT

    UI --> CHAT
    CHAT -->|"POST /search"| RET
    RET --> |"Vector search and payload retrieval"| QDRANT
    CHAT --> LLM
```
Dashed bidirectional arrows represent event publication
and consumption through RabbitMQ. Individual event flows
and routing keys are documented in
[Event Schemas](event-schemas.md).

## Service Responsibilities

- **Ingestion:** Queues discovery requests through RabbitMQ using DocumentDiscoveryRequested. The Ingestion worker discovers MARP PDF URLs, stores them in SQLite and publishes DocumentDiscovered events. It also consumes DocumentExtractionFailed events and updates the corresponding document status.
- **Extraction:** Downloads PDFs, extracts text and metadata, stores the results in SQLite, and publishes DocumentExtracted events. If extraction fails after one retry, it publishes DocumentExtractionFailed.
- **Indexing:** Retrieves extracted pages through HTTP, removes recurring headers and footers, and splits the text into sentence-aware chunks within the embedding model's token limit. Generates embeddings, stores the chunks and their metadata in Qdrant, and publishes ChunksIndexed after successful indexing.
- **Retrieval:** Combines dense vector similarity search and BM25 lexical search through score normalisation and weighted fusion. Returns the most relevant chunks alongside their source metadata through POST /search.
- **Chat:** Coordinates answer generation using Retrieval and OpenRouter. Manages user authentication, sessions and private conversation history using SQLite.
- **Frontend:** Provides a responsive web interface for authentication, submitting questions, displaying answers and citations, and accessing conversation history. Nginx serves the static frontend files and forwards API requests to the Chat service.

## Communication

Services communicate through REST APIs or RabbitMQ events.

The frontend communicates with the Chat service through an Nginx reverse proxy. Authentication, chat and conversation requests are forwarded to the Chat service within the Docker network.

RabbitMQ uses the topic exchange `marp.events` with the following routing keys:

| Event | Routing key | Queue |
|---|---|---|
| DocumentDiscoveryRequested | discovery.requested | ingestion.discovery |
| DocumentDiscovered | document.discovered | extraction.documents |
| DocumentExtracted | document.extracted | indexing.documents |
| ChunksIndexed | chunks.indexed | indexing.completed |
| DocumentExtractionFailed | document.extraction.failed | ingestion.extraction.failed |

The ChunksIndexed event is published and routed to its queue but currently has no downstream consumer.

DocumentExtractionFailed is consumed by the Ingestion Worker, which updates the status of the corresponding document.

For event schemas, payload examples and producer-consumer relationships, see [Event Schemas](event-schemas.md).

## Processing Flow

Document Processing:

Document processing happens asynchronously, before users submit questions. The Ingestion API publishes DocumentDiscoveryRequested to RabbitMQ. The Ingestion worker consumes the request, discovers MARP PDF URLs, stores them in SQLite and publishes DocumentDiscovered events. Failed discovery jobs are requeued for retry.

Extraction downloads the PDFs, extracts text and metadata, stores them in SQLite, and publishes DocumentExtracted. Indexing then retrieves the extracted pages, applies preprocessing and sentence-aware chunking, generates embeddings and stores the results in the `marp_chunks_v2` collection before publishing ChunksIndexed. If Extraction fails after retrying, it publishes DocumentExtractionFailed. The Ingestion Worker consumes this event and records the document as extraction_failed.

Question Answering:

Users register and log in through the Frontend. Chat validates the session and checks conversation ownership before processing authenticated requests.

When a user submits a question, Chat sends it to Retrieval through the /search endpoint.  Retrieval generates a query embedding and performs dense search in Qdrant. It also retrieves the indexed chunk texts to calculate BM25 scores. Both candidate sets are normalised and combined using weighted fusion to obtain the final ranked results.

Chat then sends the retrieved context to OpenRouter, which generates an answer based on the provided information. Finally, Chat returns the answer with citations containing the document title, page number and URL.

The frontend displays the answer and clickable citations. Users can create new conversations or reopen previous conversations stored by the Chat service.

## Verification

See [End-to-End Testing](sprint2/end-to-end-testing.md) for the verification of the integrated system, including document processing, authentication, session isolation and extraction failure handling.