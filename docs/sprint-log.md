# Sprint 1 Log

## Sprint Goal

Build a functional MARP-Guide prototype using microservices, event-driven communication and Docker, supporting the complete workflow from PDF discovery to RAG-based question answering.

## Work Completed

| Area | Work |
|---|---|
| Architecture | Defined service responsibilities, REST interfaces and RabbitMQ events |
| Ingestion | Implemented MARP PDF discovery and event publishing |
| Extraction | Implemented PDF downloading, text extraction and metadata storage |
| Indexing | Implemented text chunking, embeddings and Qdrant integration |
| Retrieval | Implemented semantic search through the `/search` endpoint |
| Chat | Integrated Retrieval and OpenRouter for cited answers |
| Integration | Connected and tested the complete pipeline using Docker Compose |

## Progress Tracking

Tasks were tracked through GitHub Issues and the Sprint 1 project board. Implementation work was developed in separate Git branches before integration.

## Challenges

Initial team coordination slowed progress, and integrating independently developed services required resolving a few configuration issues. However, defining the API contracts, event schemas and communication methods beforehand made integration considerably easier.

Centralising RabbitMQ exchanges, queues and bindings in `definitions.json` also helped maintain consistent messaging configuration across services.

Docker builds were time-consuming due to machine learning dependencies.

## Sprint Outcome

The complete pipeline was tested using real MARP PDF documents. The system can discover, extract, index and retrieve documents before generating cited answers.

Remaining limitations include basic word-based chunking and inconsistent citation quality, which can be improved in future iterations.