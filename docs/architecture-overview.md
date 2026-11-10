# MARP-Guide Architecture Overview

MARP-Guide uses five Python microservices, RabbitMQ for event-driven communication, and Qdrant for vector search.

## Architecture Diagram

```mermaid
flowchart LR
    ING["Ingestion"]
    EXT["Extraction"]
    IDX["Indexing"]
    RET["Retrieval"]
    CHAT["Chat"]

    MQ["RabbitMQ"]
    SQLITE[("SQLite")]
    QDRANT[("Qdrant")]
    LLM["OpenRouter LLM"]

    ING -->|"DocumentDiscovered"| MQ
    MQ -->|"document.discovered"| EXT

    EXT -->|"DocumentExtracted"| MQ
    MQ -->|"document.extracted"| IDX

    IDX -->|"ChunksIndexed"| MQ

    IDX -->|"GET document pages"| EXT
    EXT --> SQLITE
    IDX -->|"Store embeddings"| QDRANT

    CHAT -->|"POST /search"| RET
    RET -->|"Vector search"| QDRANT
    CHAT -->|"HTTP API"| LLM
```

## Service Responsibilities

- **Ingestion:** Discovers MARP PDF URLs and publishes DocumentDiscovered events.
- **Extraction:** Downloads PDFs, extracts text and metadata, stores the results in SQLite, and publishes DocumentExtracted events.
- **Indexing:** Retrieves extracted pages through HTTP, splits them into chunks, generates embeddings and stores them in Qdrant. Publishes ChunksIndexed after successful indexing.
- **Retrieval:** Uses vector similarity search to return relevant chunks with document metadata through POST /search.
- **Chat:** Retrieves relevant chunks and uses OpenRouter to generate answers with citations through POST /chat.

## Communication

Services communicate through REST APIs or RabbitMQ events.

RabbitMQ uses the topic exchange `marp.events` with three routing keys:

| Event | Routing key | Queue |
|---|---|---|
| DocumentDiscovered | document.discovered | extraction.documents |
| DocumentExtracted | document.extracted | indexing.documents |
| ChunksIndexed | chunks.indexed | indexing.completed |

The ChunksIndexed event is stored in its queue but has no consumer yet (for Sprint 1).

## Processing Flow

Document Processing:

Document processing happens asynchronously, before users submit questions. Ingestion discovers MARP PDF URLs and publishes DocumentDiscovered events through RabbitMQ.

Extraction downloads the PDFs, extracts text and metadata, stores them in SQLite, and publishes DocumentExtracted. Indexing then retrieves the extracted pages, generates chunks and embeddings, and stores them in Qdrant before publishing ChunksIndexed.

Question Answering:

When a user submits a question, Chat sends it to Retrieval through the /search endpoint. Retrieval generates a query embedding and searches Qdrant for the most relevant chunks.

Chat then sends the retrieved context to OpenRouter, which generates an answer based on the provided information. Finally, Chat returns the answer with citations containing the document title, page number and URL.
