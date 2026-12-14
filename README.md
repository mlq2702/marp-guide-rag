
# MARP-Guide
[![CI Pipeline](https://github.com/mlq2702/marp-guide-rag/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/mlq2702/marp-guide-rag/actions/workflows/ci.yml)

MARP-Guide is a Retrieval-Augmented Generation (RAG) chatbot designed to help students find information in Lancaster University's Manual of Academic Regulations and Procedures (MARP).

The system processes official PDF documents and allows users to ask questions in natural language. Answers are generated using relevant document excerpts and include citations to their sources (high precision for the citations is still on the works).

## Architecture

MARP-Guide follows a microservices and event-driven architecture, consisting of five Python services supported by RabbitMQ and Qdrant.

```mermaid
flowchart LR
    ING["Ingestion"] --> MQ["RabbitMQ"]
    MQ --> EXT["Extraction"]
    EXT --> MQ
    MQ --> IDX["Indexing"]
    IDX --> Q[("Qdrant")]

    CHAT["Chat"] --> RET["Retrieval"]
    RET --> Q
    CHAT --> LLM["OpenRouter"]
```

Document discovery, extraction and indexing happen asynchronously through RabbitMQ.
When users submit questions, Chat communicates with Retrieval to obtain relevant document chunks before requesting an answer from OpenRouter.

For more details, see [Architecture Overview](docs/architecture-overview.md).

## Technology Stack

- **Python 3.11 and FastAPI:** Microservices and REST APIs.
- **RabbitMQ:** Event-driven communication between services.
- **SQLite:** Storage for extracted document data.
- **Sentence Transformers and MiniLM:** Text embeddings.
- **Qdrant:** Vector storage and similarity search.
- **OpenRouter:** LLM-based answer generation.
- **Docker and Docker Compose:** Containerisation and orchestration.

For the complete list, see [Technology Stack](docs/tech-stack.md).


### Requirements to run

- Docker Desktop with Docker Compose
- An OpenRouter API key
- Internet access for downloading documents, the embedding model and generating answers

### Setup

**1. Clone the repository:**

```bash
git clone <REPOSITORY_URL>
cd marp-guide-rag
```

**2. Create your environment file:**

Copy `.env.example` to `.env`.

```powershell
Copy-Item .env.example .env
```

This creates a new `.env` file containing a copy of `.env.example`.

Open the newly created `.env` file and replace `YOUR_OPENROUTER_API_KEY` with your own OpenRouter API key. The RabbitMQ credentials are already configured for the local demonstration environment.

Reminder: do not commit `.env`, as it contains your private API key.

**3. Start the application:**

```bash
docker compose up -d --build
```

Docker Compose starts the five microservices, RabbitMQ and Qdrant. The initial build may take longer (In our initial local testing it took 17 min) because machine learning dependencies and the embedding model must be downloaded.

**4. Check container status:**

```bash
docker compose ps
```

All seven containers should be running. Indexing operates as a background worker rather than exposing a REST API.

## API Usage
notes:
The following examples use Windows PowerShell. The API endpoints are accessible through `localhost` because Docker Compose exposes the services' ports to the host machine.


### 1. Discover MARP Documents

Trigger document discovery through the Ingestion service:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8004/documents/discover"
```

Ingestion publishes document discovery events. Extraction and Indexing then process the documents asynchronously.

### 2. Monitor Document Indexing

After triggering document discovery, the documents are processed asynchronously. You can inspect the Indexing service logs using:

```powershell
docker compose logs --tail=30 indexing
```

To check how many chunks are currently stored in Qdrant:

```powershell
(Invoke-RestMethod "http://127.0.0.1:6333/collections/marp_chunks_v2").result.points_count
```

Wait until document processing has completed before submitting questions. The number of stored chunks may vary depending on the documents discovered.


### 3. Ask the Chatbot

Send a question to the Chat service:

```powershell
$body = @{
    message = "Under what circumstances can a student submit an academic appeal?"
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
    -Uri "http://localhost:8002/chat" `
    -ContentType "application/json" `
    -Body $body
```

The response contains an LLM-generated answer and citations referencing the retrieved MARP documents.

### Other Interfaces

- **RabbitMQ Management:** http://localhost:15672
- **Qdrant:** http://localhost:6333/dashboard
- **Chat API documentation:** http://localhost:8002/docs
- **Retrieval API documentation:** http://localhost:8001/docs

## Additional Documentation

- [API Contracts](docs/api-contracts.md)
- [Event Schemas](docs/event-schemas.md)
- [Extraction Service](docs/extraction.md)
- [Continuous Integration](docs/continuous-integration.md)
- [Answer and Citation Evaluation](docs/answer-final-evaluation.md)

## Current Scope

Sprint 1 implements PDF discovery, text extraction, vector indexing, semantic retrieval and RAG-based question answering.

Current limitations include basic word-based chunking, vector-only retrieval and citation quality that may vary depending on the retrieved excerpts. Further improvements are planned for subsequent development.

### Migrating an existing Sprint 1 installation

Sprint 2 introduces sentence-aware chunking and uses the
`marp_chunks_v2` Qdrant collection.

For an existing installation containing the original `marp_chunks`
collection, the documents must be reindexed before starting the
updated Indexing and Retrieval services.

Stop the existing application services before performing the migration to prevent concurrent indexing operations.

With the required Python dependencies installed, start only
the existing Qdrant and Extraction infrastructure:

```powershell
docker compose up -d --no-build qdrant extraction
```

Once both services are available, execute:

```powershell
python scripts/reindex_documents.py
```

The script retrieves existing document versions from Extraction,
reuses the current Indexing pipeline and stores the resulting
chunks in the new collection.

The original collection is preserved. The script refuses to
overwrite an existing target collection.

If the migration fails, inspect the partially created collection
before attempting recovery.

Fresh installations do not require this migration. Their documents
are indexed through the normal event-driven pipeline.
