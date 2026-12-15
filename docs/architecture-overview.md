# MARP-Guide Architecture Overview

MARP-Guide uses five Python microservices, RabbitMQ for event-driven communication, and Qdrant storing and retrieving indexed document chunks. Retrieval combines semantic and lexical search to provide relevant context for answer generation.

The system also includes a web frontend built using HTML, CSS and JavaScript, served through Nginx. Users can register, log in, submit questions and access their private conversation history.

## Architecture Diagram

```mermaid
flowchart LR
    USER["User"]
    FRONT["Frontend / Nginx"]
    ING["Ingestion API"]
    WORKER["Ingestion Worker"]
    EXT["Extraction"]
    IDX["Indexing"]
    RET["Retrieval"]
    CHAT["Chat"]
    MQ["RabbitMQ"]
    ING_DB[("Ingestion SQLite")]
    SQLITE[("Extraction SQLite")]
    CHAT_DB[("Chat SQLite")]
    QDRANT[("Qdrant")]
    LLM["OpenRouter LLM"]

    USER -->|"Web browser"| FRONT
    FRONT -->|"HTTP: authentication, chat and conversations"| CHAT
    CHAT --> CHAT_DB

    ING -->|"DocumentDiscoveryRequested"| MQ
    MQ -->|"discovery.requested"| WORKER
    WORKER -->|"DocumentDiscovered"| MQ
    WORKER --> ING_DB
    ING --> ING_DB

    MQ -->|"document.discovered"| EXT
    EXT -->|"DocumentExtracted"| MQ
    EXT -->|"DocumentExtractionFailed"| MQ
    MQ -->|"document.extraction.failed"| WORKER

    MQ -->|"document.extracted"| IDX
    IDX -->|"ChunksIndexed"| MQ
    IDX -->|"GET document pages"| EXT
    EXT --> SQLITE
    IDX -->|"Store chunks and embeddings"| QDRANT

    CHAT -->|"POST /search"| RET
    RET -->|"Vector search and payload retrieval"| QDRANT
    CHAT -->|"HTTP API"| LLM

    classDef sprint2 fill:#fce4e4,stroke:#8b1a2b,color:#222
    class FRONT,CHAT_DB sprint2
```

The highlighted components represent new architectural components introduced during Sprint 2. Other Sprint 2 changes include queued document discovery, extraction failure handling, hybrid search and authentication.

## Service Responsibilities

- **Ingestion:** Queues discovery requests through RabbitMQ using DocumentDiscoveryRequested. The Ingestion worker discovers MARP PDF URLs, stores them in SQLite and publishes DocumentDiscovered events. It also consumes DocumentExtractionFailed events and updates the corresponding document status.

- **Extraction:** Downloads PDFs, extracts text and metadata, stores the results in SQLite, and publishes DocumentExtracted events. If extraction fails after one retry, it publishes DocumentExtractionFailed.

- **Indexing:** Retrieves extracted pages through HTTP, removes recurring headers and footers, and splits the text into sentence-aware chunks within the embedding model's token limit. Generates embeddings, stores the chunks and their metadata in Qdrant, and publishes ChunksIndexed after successful indexing.

- **Retrieval:** Combines dense vector similarity search and BM25 lexical search through score normalisation and weighted fusion. Returns the most relevant chunks alongside their source metadata through POST /search.

- **Chat:** Retrieves relevant chunks and uses OpenRouter to generate answers with citations through POST /chat. It also handles user registration, authentication, session management and private conversation history using SQLite.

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

The ChunksIndexed event is stored in its queue but currently has no consumer.

The complete event structures are documented in [event-schemas.md](event-schemas.md).

## Processing Flow

Document Processing:

Document processing happens asynchronously, before users submit questions. The Ingestion API publishes DocumentDiscoveryRequested to RabbitMQ. The Ingestion worker consumes the request, discovers MARP PDF URLs, stores them in SQLite and publishes DocumentDiscovered events. Failed discovery jobs are requeued for retry.

Extraction downloads the PDFs, extracts text and metadata, stores them in SQLite, and publishes DocumentExtracted. Indexing then retrieves the extracted pages, applies preprocessing and sentence-aware chunking, generates embeddings and stores the results in the `marp_chunks_v2` collection before publishing ChunksIndexed.

If extraction fails, the original message is requeued once. If the second attempt also fails, Extraction publishes DocumentExtractionFailed. Ingestion consumes this event and updates the corresponding document status to `extraction_failed`.

Authentication and Session Management:

Users access the frontend through their web browser at `http://localhost:3000`. They can register or log in using their email address and password.

Authentication requests are forwarded through Nginx to the Chat service. The Chat service manages user accounts and cookie-based sessions. Users must be authenticated before submitting questions or accessing their private conversation history.

Question Answering:

When an authenticated user submits a question through the frontend, Nginx forwards the request to the Chat service.

Chat sends the question to Retrieval through the /search endpoint. Retrieval generates a query embedding and performs dense search in Qdrant. It also retrieves the indexed chunk texts to calculate BM25 scores. Both candidate sets are normalised and combined using weighted fusion to obtain the final ranked results.

Chat then sends the retrieved context to OpenRouter, which generates an answer based on the provided information. Finally, Chat returns the answer with citations containing the document title, page number and URL.

The frontend displays the answer and clickable citations. Users can create new conversations or reopen previous conversations stored by the Chat service.

## Changes Since Assessment 1

- Introduction of queued document discovery through RabbitMQ.
- Improved Extraction reliability, SQLite integrity and automated testing.
- Introduction of DocumentExtractionFailed and extraction retry handling.
- Improved preprocessing and token-aware chunking.
- Implementation of hybrid search combining vector search and BM25.
- Implementation of user authentication and session management.
- Persistent private conversation history.
- Implementation of a responsive web frontend.
- Integration of Nginx and the frontend into Docker Compose.
- Extended automated testing and continuous integration.