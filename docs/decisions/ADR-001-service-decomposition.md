ADR-001: Microservices Decomposition

STATUS: Accepted (partially superseded by ADR-007)
NOTE: The Authentication service boundary described in this
ADR was revised during Sprint 2. See
[ADR-007](ADR-007-authentication-service-boundary.md).

CONTEXT: Initial architectural decisions regarding the microservices in this project. Mainly how the microservices will be divided and their high-level responsibilities.

ALTERNATIVES CONSIDERED:
Both alternatives consider Authentication as an additional service for Sprint 2.
5 services: Ingestion (with text Extraction included), Indexing, Retrieval, Chat, Authentication.
6 services: ingestion, Extraction, Indexing, Retrieval, Chat, Authentication.

DECISION: 6 services->Ingestion, Extraction, Indexing, Retrieval, Chat, Authentication(Planned for Sprint 2)

Ingestion: Discovers and tracks MARP PDF sources, identifies potentially updated documents and notifies downstream services when processing is required.

Extraction: Downloads PDFs from discovered URLs, verifies content changes, extracts page-level text and metadata, maintains document versions and makes extracted content available for indexing.

Indexing: Processes extracted text into chunks and embeddings, maintaining the searchable document representations in a vector database.

Retrieval: Receives queries from Chat, generates query embeddings and retrieves the most relevant document chunks alongside their source metadata.

Chat: Coordinates the RAG workflow, retrieves relevant context, constructs prompts, generates answers through an LLM and returns responses with source citations.

Authentication: Manages user registration, credential verification and sessions, providing authentication mechanisms for accessing Chat.

RATIONALE: 
We chose to separate Ingestion and Extraction because discovering and tracking document version involves different responsibilities from downloading and processing their content. This separation also allows both services to be maintained and scaled independently if necessary.

Indexing, Retrieval and Chat remain independent because they handle different stages of the RAG system, from preparing searchable documents to finding relevant information and generating answers. Authentication is also kept separate to avoid mixing user credentials and session management with the RAG functionality.

CONSEQUENCES:
The architecture provides clearer responsibilities and allows services to be developed and maintained independently. However, having more services introduces additional communication, deployment and integration complexity that must be managed.

