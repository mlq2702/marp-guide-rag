# MARP-Guide Technology Stack

## Programming Language

- Python 3.11: Used across all five microservices.

## Backend and Communication

- FastAPI: REST APIs for Ingestion, Extraction, Retrieval and Chat.

- Uvicorn: ASGI server used to run the FastAPI applications.

- RabbitMQ: Message broker for asynchronous communication between services.

- Pika: Python client used to publish and consume RabbitMQ events.

- HTTPX: HTTP client used by Ingestion and Extraction.

- Requests: HTTP client used by Indexing and Chat.

## Document Processing

- pdfplumber: Extracts text from MARP PDF documents.

- SQLite: Stores document metadata in Ingestion, document versions and pages in Extraction, and user accounts, sessions and conversations in Chat.

## Indexing and Retrieval

- Sentence Transformers: Generates document and query embeddings.

- all-MiniLM-L6-v2: Embedding model producing 384-dimensional vectors.

- PyTorch: Machine learning backend used by Sentence Transformers.

- Qdrant: Vector database for storing chunks, embeddings, metadata, and cosine similarity search.

- BM25: Lexical search used alongside vector search.

## Answer Generation

- OpenRouter: API provider used for LLM-based answer generation.

- Retrieval-Augmented Generation (RAG): Answers are generated using retrieved MARP document excerpts.

## Frontend

- HTML, CSS and JavaScript: Used to build the web interface, handle user authentication and communicate with the Chat API.

- Nginx: Serves the frontend and forwards API requests to Chat.

## Infrastructure

- Docker & Docker Compose: Containerise and orchestrate all nine components.

- Docker volumes: Persist data across container restarts.

## Implemented Events

- DocumentDiscovered: Ingestion to Extraction.

- DocumentExtracted: Extraction to Indexing.

- ChunksIndexed: Published by Indexing after successful storage in Qdrant.

- DocumentDiscoveryRequested: Ingestion API to Ingestion worker.

- DocumentExtractionFailed: Extraction to Ingestion after extraction fails twice.