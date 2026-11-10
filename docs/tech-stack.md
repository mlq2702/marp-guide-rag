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
- SQLite: Stores extracted documents and metadata in Extraction (later to be used for document version updating).

## Indexing and Retrieval
- Sentence Transformers: Generates document and query embeddings.
- all-MiniLM-L6-v2: Embedding model producing 384-dimensional vectors.
- PyTorch: Machine learning backend used by Sentence Transformers.
- Qdrant: Vector database for storing chunks, embeddings, metadata, and cosine similarity search.

## Answer Generation
- OpenRouter: API provider used for LLM-based answer generation.
- Retrieval-Augmented Generation (RAG): Answers are generated using retrieved MARP document excerpts.

## Infrastructure
- Docker & Docker Compose: Containerise and orchestrate all seven components.
- Docker volumes: Persist data across container restarts.

## Implemented Events
- DocumentDiscovered: Ingestion to Extraction.
- DocumentExtracted: Extraction to Indexing.
- ChunksIndexed: Published by Indexing after successful storage in Qdrant.
