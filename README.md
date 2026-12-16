
# MARP-Guide
[![CI Pipeline](https://github.com/mlq2702/marp-guide-rag/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/mlq2702/marp-guide-rag/actions/workflows/ci.yml)

MARP-Guide is a Retrieval-Augmented Generation (RAG) chatbot designed to help students find information in Lancaster University's Manual of Academic Regulations and Procedures (MARP).

The system processes official PDF documents and allows users to ask questions in natural language. Answers are generated using relevant document excerpts and include citations to their sources.

## Architecture


## Architecture

MARP-Guide follows a microservices and event-driven architecture, consisting of five Python microservices supported by RabbitMQ and Qdrant.

![MARP-Guide Architecture](docs/assets/architecture-overview.png)

Document discovery, extraction and indexing happen asynchronously through RabbitMQ.

Users interact with the system through an Nginx-based web frontend. Chat manages authentication, private conversations and answer generation, while Retrieval combines dense vector search with BM25 lexical search.

For more details, see [Architecture Overview](docs/architecture-overview.md).


## Technology Stack

- **Python 3.11/3.12 and FastAPI:** Microservices and REST APIs.
- **RabbitMQ:** Event-driven communication between services.
- **SQLite:** Persistent storage for document metadata, extracted text, user accounts, sessions and conversations.
- **Sentence Transformers and MiniLM:** Text embeddings.
- **Qdrant:** Vector storage and dense similarity search.
- **OpenRouter:** LLM-based answer generation.
- **Docker and Docker Compose:** Containerisation and orchestration.
- **HTML, CSS and JavaScript:** Web frontend.
- **Nginx:** Static file serving and reverse proxy.
- **Pytest, Ruff and GitHub Actions:** Automated testing, linting and continuous integration.

For the complete list, see [Technology Stack](docs/tech-stack.md).


### Requirements to run

- Docker Desktop with Docker Compose
- An OpenRouter API key
- Internet access for downloading documents, the embedding model and generating answers

### Setup

**1. Clone the repository:**

```bash
git clone https://github.com/mlq2702/marp-guide-rag.git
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
docker compose up -d --build --wait --wait-timeout 300
```

Docker Compose starts nine containers, including the five Python microservices, the Ingestion Worker, Frontend, RabbitMQ and Qdrant.

The initial build may take longer because machine learning dependencies and the embedding model must be downloaded.

**4. Check container status:**

```bash
docker compose ps
```

All nine containers should be running. Indexing and the Ingestion Worker process document-related events in the background.

## Using MARP-Guide
notes:
The following examples use Windows PowerShell. The API endpoints are accessible through `localhost` because Docker Compose exposes the services' ports to the host machine.


### 1. Discover MARP Documents

Trigger document discovery through the Ingestion service:

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8004/documents/discover"
```

The Ingestion API publishes a DocumentDiscoveryRequested event and returns HTTP 202. The Ingestion Worker discovers the documents, which are subsequently processed by Extraction and Indexing.

### 2. Monitor Document Indexing

After triggering document discovery, the documents are processed asynchronously. You can inspect the Indexing service logs using:

```powershell
docker compose logs --tail=30 ingestion-worker extraction indexing
```

To check how many chunks are currently stored in Qdrant:

```powershell
(Invoke-RestMethod "http://127.0.0.1:6333/collections/marp_chunks_v2").result.points_count
```

Wait until document processing has completed before submitting questions. The number of stored chunks may vary depending on the documents discovered.


### 3. Ask the Chatbot


### 3. Use the Chatbot

Once document processing has completed, open:

http://localhost:3000

Register an account, log in and submit a question.

The interface displays generated answers with clickable document citations and provides access to private conversation history.

Previous conversations remain available in the sidebar after logging out and back in. The frontend also supports smaller screens through a collapsible sidebar.

For authenticated API requests, see [API Contracts](docs/api-contracts.md).

When using the API directly, the client must retain the session cookie received after logging in.

### Other Interfaces

- **RabbitMQ Management:** http://localhost:15672
- **Qdrant:** http://localhost:6333/dashboard
- **Chat API documentation:** http://localhost:8002/docs
- **Retrieval API documentation:** http://localhost:8001/docs

## Additional Documentation

- [API Contracts](docs/api-contracts.md)
- [Event Schemas](docs/event-schemas.md)
- [Extraction Service](docs/extraction.md)
- [Continuous Integration](docs/sprint2/continuous-integration.md)
- [Answer and Citation Evaluation](docs/sprint2/answer-final-evaluation.md)
- [Additional Features Design](docs/additional-features-design.md)
- [Architectural Decisions](docs/decisions/)
- [Chunking Evaluation](docs/sprint2/chunking-evaluation.md)
- [Answer Generation](docs/sprint2/answer-generation.md)
- [End-to-End Testing](docs/sprint2/end-to-end-testing.md)
- [E2E Verification Scripts](tests/e2e/)
- [Sprint 2 Planning](docs/sprint2/sprint-2-plan.md)
- [Sprint 2 Log](docs/sprint2/sprint-2-log.md)

## Current Scope

Sprint 2 extends the original RAG pipeline with:

- Asynchronous document discovery and extraction failure handling.
- Sentence-aware and token-limited chunking.
- Hybrid search using dense retrieval and BM25.
- Grounded answer generation with validated citation references.
- User authentication and private conversation history.
- A responsive web frontend.
- Automated testing and CI quality gates.

## Known Limitations

- Some citations may be semantically imprecise.
- ChunksIndexed currently has no downstream consumer.
- Conversation history is stored but is not used as additional LLM context.
- Document availability and OpenRouter availability remain external dependencies.

## Stopping the Application

```bash
docker compose down
```

Do not remove the Docker volumes unless you want to reset the stored data.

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
