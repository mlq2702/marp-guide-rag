# MARP-Guide Technology Stack

## Programming Language
- Python 3.11: Used by Extraction, Indexing, Retrieval and Chat.
- Python 3.12: Used by Ingestion.

## Backend and Communication
- FastAPI: REST APIs for Ingestion, Extraction, Retrieval and Chat.
- Uvicorn: ASGI server used to run the FastAPI applications.
- RabbitMQ: Message broker for asynchronous communication between services.
- Pika: Python client used to publish and consume RabbitMQ events.
- HTTPX: HTTP client used by Ingestion and Extraction.
- Requests: HTTP client used by Indexing and Chat.

## Document Processing
- pdfplumber: Extracts text from MARP PDF documents.

## Persistent Storage
- SQLite: Stores document metadata in Ingestion, document versions and pages in Extraction, and user accounts, sessions and conversations in Chat.

## Indexing and Retrieval
- Sentence Transformers: Generates document and query embeddings.
- all-MiniLM-L6-v2: Embedding model producing 384-dimensional vectors.
- PyTorch: Machine learning backend used by Sentence Transformers.
- Qdrant: Vector database for storing chunks, embeddings, metadata, and cosine similarity search.

## Answer Generation
- OpenRouter: API provider used for LLM-based answer generation.
- Model: `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`, configured through the OPENROUTER_MODEL environment variable.
- Retrieval-Augmented Generation (RAG): Answers are generated using retrieved MARP document excerpts.

## Authentication
- Argon2-cffi: Password hashing and verification.
- Python secrets: Secure random session token generation.
- Python hashlib: SHA-256 hashing of session tokens.

## Frontend
- HTML, CSS and JavaScript: Used to build the web interface, handle user authentication and communicate with the Chat API.
- Nginx: Serves the frontend and forwards API requests to Chat.

## Infrastructure
- Docker & Docker Compose: Containerise and orchestrate all all nine containers.
- Docker volumes: Persist data across container restarts.

## Testing and Continuous Integration
- Pytest: Unit and integration testing.
- pytest-cov: Test coverage reporting.
- Ruff: Automated Python linting.
- GitHub Actions: Automated CI pipeline.

## Implemented Events
- DocumentDiscoveryRequested: Ingestion API to Ingestion Worker.
- DocumentDiscovered: Ingestion Worker to Extraction.
- DocumentExtracted: Extraction to Indexing.
- ChunksIndexed: Published by Indexing, currently without a consumer.
- DocumentExtractionFailed: Extraction to Ingestion Worker.

See [Event Schemas](event-schemas.md) for further details.
