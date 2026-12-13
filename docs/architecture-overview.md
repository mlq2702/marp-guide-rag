# MARP-Guide Architecture Overview

MARP-Guide uses five Python microservices, RabbitMQ for event-driven communication, and Qdrant storing and retrieving indexed document chunks. Retrieval combines semantic and lexical search to provide relevant context for answer generation.

## Architecture Diagram

```mermaid
flowchart LR
    ING["Ingestion API"]
    WORKER["Ingestion Worker"]
    EXT["Extraction"]
    IDX["Indexing"]
    RET["Retrieval"]
    CHAT["Chat"]

    MQ["RabbitMQ"]
    ING_DB[("Ingestion SQLite")]
    SQLITE[("SQLite")]
    QDRANT[("Qdrant")]
    LLM["OpenRouter LLM"]

    ING -->|"DocumentDiscoveryRequested"| MQ
    MQ -->|"discovery.requested"| WORKER

    WORKER -->|"DocumentDiscovered"| MQ
    WORKER --> ING_DB
    ING --> ING_DB

    MQ -->|"document.discovered"| EXT

    EXT -->|"DocumentExtracted"| MQ
    MQ -->|"document.extracted"| IDX

    IDX -->|"ChunksIndexed"| MQ

    IDX -->|"GET document pages"| EXT
    EXT --> SQLITE
    IDX -->|"Store chunks and embeddings"| QDRANT

    CHAT -->|"POST /search"| RET
    RET -->|"Vector search and payload retrieval"| QDRANT
    CHAT -->|"HTTP API"| LLM
```

## Service Responsibilities

- **Ingestion:** Queues discovery requests through RabbitMQ using DocumentDiscoveryRequested. The Ingestion worker discovers MARP PDF URLs, stores them in SQLite and publishes DocumentDiscovered events.
- **Extraction:** Downloads PDFs, extracts text and metadata, stores the results in SQLite, and publishes DocumentExtracted events.
- **Indexing:** Retrieves extracted pages through HTTP, removes recurring headers and footers, and splits the text into sentence-aware chunks within the embedding model's token limit. Generates embeddings, stores the chunks and their metadata in Qdrant, and publishes ChunksIndexed after successful indexing.
- **Retrieval:** Combines dense vector similarity search and BM25 lexical search through score normalisation and weighted fusion. Returns the most relevant chunks alongside their source metadata through POST /search.
- **Chat:** Retrieves relevant chunks and uses OpenRouter to generate answers with citations through POST /chat.

## Communication

Services communicate through REST APIs or RabbitMQ events.

RabbitMQ uses the topic exchange `marp.events` with the following routing keys:

| Event | Routing key | Queue |
|---|---|---|
| DocumentDiscoveryRequested | discovery.requested | ingestion.discovery |
| DocumentDiscovered | document.discovered | extraction.documents |
| DocumentExtracted | document.extracted | indexing.documents |
| ChunksIndexed | chunks.indexed | indexing.completed |

The ChunksIndexed event is stored in its queue but has no consumer yet (for Sprint 1).

## Processing Flow

Document Processing:

Document processing happens asynchronously, before users submit questions. The Ingestion API publishes DocumentDiscoveryRequested to RabbitMQ. The Ingestion worker consumes the request, discovers MARP PDF URLs, stores them in SQLite and publishes DocumentDiscovered events. Failed discovery jobs are requeued for retry.

Extraction downloads the PDFs, extracts text and metadata, stores them in SQLite, and publishes DocumentExtracted. Indexing then retrieves the extracted pages, applies preprocessing and sentence-aware chunking, generates embeddings and stores the results in the `marp_chunks_v2` collection before publishing ChunksIndexed.

Question Answering:

When a user submits a question, Chat sends it to Retrieval through the /search endpoint.  Retrieval generates a query embedding and performs dense search in Qdrant. It also retrieves the indexed chunk texts to calculate BM25 scores. Both candidate sets are normalised and combined using weighted fusion to obtain the final ranked results.

Chat then sends the retrieved context to OpenRouter, which generates an answer based on the provided information. Finally, Chat returns the answer with citations containing the document title, page number and URL.
