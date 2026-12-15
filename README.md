# MARP-Guide

[![CI Pipeline](https://github.com/mlq2702/marp-guide-rag/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/mlq2702/marp-guide-rag/actions/workflows/ci.yml)

MARP-Guide is a Retrieval-Augmented Generation (RAG) chatbot designed to help students find information in Lancaster University's Manual of Academic Regulations and Procedures (MARP).

The system processes official PDF documents and allows users to ask questions through a web interface. Answers are generated using relevant document excerpts and include citations to the original PDFs. Users can also create an account and access their previous conversations.
Users can create an account, log in and access their previous conversations.

## Architecture

MARP-Guide follows a microservices and event-driven architecture, consisting of five Python services supported by RabbitMQ and Qdrant. The frontend is served through Nginx.

```mermaid
flowchart LR
    USER["User"] --> FRONT["Frontend / Nginx"]
    FRONT --> CHAT["Chat"]
    ING["Ingestion"] --> MQ["RabbitMQ"]
    MQ --> EXT["Extraction"]
    EXT --> MQ
    MQ --> ING
    MQ --> IDX["Indexing"]
    IDX --> Q[("Qdrant")]
    CHAT --> RET["Retrieval"]
    RET --> Q
    CHAT --> LLM["OpenRouter"]
    CHAT --> DB[("Chat SQLite")]
```

Document discovery, extraction and indexing happen asynchronously through RabbitMQ.

When a user submits a question, the frontend forwards the request to Chat through Nginx. Chat communicates with Retrieval to find relevant document chunks before requesting an answer from OpenRouter.

For more details, see [Architecture Overview](docs/architecture-overview.md).

## Technology Stack

- **Python and FastAPI:** Backend services and REST APIs.
- **RabbitMQ:** Communication between services through events.
- **SQLite:** Document storage, user accounts, sessions and conversations.
- **Sentence Transformers and MiniLM:** Text embeddings.
- **Qdrant:** Vector storage and similarity search.
- **BM25:** Lexical search.
- **OpenRouter:** Answer generation.
- **HTML, CSS and JavaScript:** Frontend.
- **Nginx:** Web server and reverse proxy.
- **Docker and Docker Compose:** Running the services.
- **pytest:** Automated testing.
- **GitHub Actions:** Continuous integration.
- **HTML, CSS and JavaScript:** Web interface.
- **Nginx:** Serves the frontend and forwards requests to Chat.
- **BM25:** Lexical search used alongside vector search.

## Requirements to run

- Docker Desktop with Docker Compose
- An OpenRouter API key
- Internet access
- Enough disk space for the Docker images and document storage

## Setup

**1. Clone the repository:**

```bash
git clone https://github.com/mlq2702/marp-guide-rag.git
cd marp-guide-rag
git checkout develop
```

**2. Create your environment file:**

Copy `.env.example` to `.env`.

On macOS/Linux:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

```powershell
cp .env.example .env
```

Open `.env` and replace `YOUR_OPENROUTER_API_KEY` with your own API key. Keep the model specified in `.env.example`.

The RabbitMQ credentials are already configured for local use.

Do not commit `.env` as it contains your private API key.

**3. Start the application:**

```bash
docker compose up -d --build
```

The first build may take a while because the dependencies and embedding model need to be downloaded.

**4. Check container status:**

```bash
docker compose ps
```

All nine containers should be running:
- Ingestion
- Ingestion worker
- Extraction
- Indexing
- Retrieval
- Chat
- Frontend
- RabbitMQ
- Qdrant

Indexing runs as a background worker rather than exposing a REST API.

## Document Discovery and Indexing

### 1. Discover MARP Documents

Before using the chatbot for the first time, trigger document discovery.

On macOS/Linux:

```bash
curl -X POST http://localhost:8004/documents/discover
```

On Windows PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8004/documents/discover"
```

The documents are then downloaded, extracted and indexed asynchronously.

### 2. Monitor Document Indexing
To check the progress:

```bash
docker compose logs --tail=30 ingestion-worker extraction indexing
```

To check the number of chunks stored in Qdrant:

On macOS/Linux:

```bash
curl http://localhost:6333/collections/marp_chunks_v2
```

On Windows PowerShell:

```powershell
(Invoke-RestMethod "http://127.0.0.1:6333/collections/marp_chunks_v2").result.points_count
```

Wait until indexing has completed before asking questions. Otherwise, the chatbot may not have enough information to generate an answer.

## Using the Chatbot
Once the documents have been indexed, open http://localhost:3000 in your browser.

You will need to register an account before using the chatbot. After logging in you can ask questions, open the cited PDF pages and start new conversations. Previous conversations are saved and can be accessed from the sidebar, even after logging out and back in.

Conversation history is saved per user and remains available after logging in again.

The frontend also supports smaller screens through a collapsible sidebar.

## API Usage
The REST endpoints are accessible through localhost.

The Chat and conversation endpoints require authentication. When using the API directly, the client must retain the session cookie received after logging in.

See [API Contracts](docs/api-contracts.md) for the available endpoints and request and response examples.

### Other Interfaces
- **Web interface:** http://localhost:3000
- **RabbitMQ Management:** http://localhost:15672
- **Qdrant:** http://localhost:6333/dashboard
- **Chat API documentation:** http://localhost:8002/docs
- **Retrieval API documentation:** http://localhost:8001/docs
- **Extraction API documentation:** http://localhost:8003/docs
- **Ingestion API documentation:** http://localhost:8004/docs

## Changes Since Assessment 1
Sprint 1 focused on document discovery, extraction, indexing, semantic retrieval and basic RAG-based question answering.
During Sprint 2, we added:

- Queued document discovery through RabbitMQ.
- Improved Extraction tests and database integrity.
- Extraction failure handling through DocumentExtractionFailed.
- Sentence-aware and token-aware chunking.
- Hybrid search using vector search and BM25.
- Improvements to answer generation and citations.
- User authentication and session management.
- Private conversation history.
- A responsive web frontend.
- Additional automated tests and CI checks.

Our selected additional features are:

- Tier 1: User Authentication and Session Management.
- Tier 2: Hybrid Search.

## Current Limitations
The quality of the answers depends on the retrieved document excerpts and the LLM. Users should still check the original MARP documents when using the chatbot.
Answer generation also depends on the availability of OpenRouter.
The ChunksIndexed event currently has no consumer.

## Additional Documentation

- [Architecture Overview](docs/architecture-overview.md)
- [Technology Stack](docs/tech-stack.md)
- [API Contracts](docs/api-contracts.md)
- [Event Schemas](docs/event-schemas.md)
- [Extraction Service](docs/extraction.md)
- [Additional Features Design](docs/additional-features-design.md)
- [Continuous Integration](docs/continuous-integration.md)
- [Answer and Citation Evaluation](docs/answer-final-evaluation.md)
- [Sprint 2 Plan](docs/sprint-2-plan.md)
- [Sprint 2 Log](docs/sprint-2-log.md)

## Stopping the Application

```bash
docker compose down
```

Do not remove the Docker volumes unless you want to reset the stored data.

## Migrating an existing Sprint 1 installation

Sprint 2 introduces sentence-aware chunking and uses the `marp_chunks_v2` Qdrant collection.

For an existing installation containing the original `marp_chunks` collection, the documents must be reindexed before starting the
updated Indexing and Retrieval services.Stop the existing application services before performing the migration to prevent concurrent indexing operations.
The script retrieves existing document versions from Extraction, reuses the current Indexing pipeline and stores the resulting
chunks in the new collection. The original collection is preserved. The script refuses to overwrite an existing target collection.

If the migration fails, inspect the partially created collection before attempting recovery.

Fresh installations do not require this migration. Their documents are indexed through the normal event-driven pipeline.