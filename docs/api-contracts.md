# API CONTRACTS

## INGESTION SERVICE API:

POST /documents/discover

Purpose: Queue the discovery of MARP PDF sources through RabbitMQ using the DocumentDiscoveryRequested event.

Request: No body.

Response: 202 Accepted

```json
{
  "job_id": "job-1",
  "status": "accepted"
}
```

The request is processed asynchronously by the Ingestion worker.

Errors:

503 Service Unavailable: The discovery request could not be published to RabbitMQ.


GET /documents

Purpose: Retrieve the list of discovered document sources and their current status.

Response: 200 OK

```json
{
  "documents": [
    {
      "document_id": "marp-001",
      "title": "Academic Regulations",
      "url": "https://example.com/regulations.pdf",
      "status": "..."
    }
  ]
}
```



## EXTRACTION SERVICE API: 

GET /documents/{document_id}/contents/{content_hash}/pages
 
Purpose: Allow Indexing to retrieve extracted text and metadata for a specific PDF 
 
- document_id: Unique identifier assigned by Ingestion.
- content_hash: Hash identifying a specific version of the PDF content.
  
Response: 200 OK

```json
{
  "document_id": "marp-001",
  "content_hash": "abc123...",
  "title": "Academic Regulations",
  "url": "https://example.com/regulations.pdf",
  "pages": [
    {
      "page_number": 1,
      "text": "Extracted text from page 1..."
    },
    {
      "page_number": 2,
      "text": "Extracted text from page 2..."
    }
  ]
}
```
Errors:

404 Not Found: The document or requested content hash does not exist.


## RETRIEVAL SERVICE API:

POST /search

Purpose: Allow Chat to retrieve the most relevant document chunks for a user query using Hybrid Search.

Body:

```json
{
  "query": "What are the grounds for an academic appeal?",
  "top_k": 5
}
```
Response: 200 OK

Request parameters:

- `query`: Non-empty natural language query.
- `top_k`: Maximum number of chunks to return, between 1 and 20. Defaults to 5.

```json
{
  "results": [
    {
      "text": "Students must...",
      "chunk_id": "...",
      "score": 0.85,
      "metadata": {
        "document_id": "...",
        "content_hash": "...",
        "title": "Academic Regulations",
        "page_number": 12,
        "url": "https://example.com/regulations.pdf"
      }
    }
  ]
}
```
Response behaviour:

- Results are ranked in descending order of combined relevance.
- The score represents a normalised weighted combination of dense and BM25 scores, ranging from 0 to 1.
- Duplicate chunks are removed using their chunk identifiers.
- Fewer than `top_k` results may be returned when there are insufficient positively scored candidates.
- Document and page metadata are preserved for citation generation.

The combined score represents relative relevance within the retrieved candidate sets. It should not be interpreted as a confidence score or as a guarantee that a chunk contains the answer.

Errors:

422 Unprocessable Content: Invalid query or parameters.



## CHAT SERVICE API:

POST /chat

Purpose: Receive a user question, coordinate retrieval and LLM generation, and return an answer with source citations.

A valid session cookie is required.

When insufficient evidence is available, the service returns
HTTP 200 with an explicit fallback answer and an empty
citation list.

Body:

```json
{
  "message": "Under what circumstances can a student submit an academic appeal?",
  "conversation_id": null
}
```

The conversation_id is optional. If it is not provided, a new
conversation is created. If provided, the conversation must
belong to the authenticated user.

Response: 200 OK

```json
{
  "answer": "According to the academic regulations...",
  "citations": [
    {
      "title": "Academic Regulations",
      "page_number": 12,
      "url": "https://example.com/regulations.pdf"
    }
  ],
  "conversation_id": "..."
}
```

Inline numerical references correspond to the positions
in the returned citation list, starting from 1.

Questions, answers and citations are stored in the user's
conversation history.

Errors:

401 Unauthorized: Missing, invalid or expired session.
403 Forbidden: Untrusted request origin.
404 Not Found: Conversation does not exist or belongs to another user.
422 Unprocessable Content: Invalid or empty message.
503 Service Unavailable: Retrieval or LLM request failure.

See [Answer Generation](sprint2/answer-generation.md) for the
generation and citation validation strategy.


## AUTHENTICATION API:

POST /auth/register

Purpose: Create a new user account.

Body:

```json
{
  "email": "student@example.com",
  "password": "ExamplePassword123"
}
```

Passwords must contain between 12 and 128 characters.

Response: 201 Created

```json
{
  "user_id": "...",
  "email": "student@example.com"
}
```

Errors:

400 Bad Request: Invalid email or password length.
403 Forbidden: Untrusted request origin.
409 Conflict: Email already registered.
422 Unprocessable Content: Invalid request body.


POST /auth/login

Purpose: Authenticate a user and create a session.

Body:

```json
{
  "email": "student@example.com",
  "password": "ExamplePassword123"
}
```

Response: 200 OK

```json
{
  "user_id": "...",
  "email": "student@example.com"
}
```

A session cookie named marp_session is returned.
The session expires after 24 hours.

Errors:

401 Unauthorized: Incorrect email or password.
403 Forbidden: Untrusted request origin.
422 Unprocessable Content: Invalid request body.


POST /auth/logout

Purpose: Invalidate the current session and remove its cookie.

Request: No body.

Response: 200 OK

```json
{
  "status": "logged out"
}
```

Errors:

403 Forbidden: Untrusted request origin.


GET /auth/me

Purpose: Retrieve the currently authenticated user.

Request: No body.

Response: 200 OK

```json
{
  "user_id": "...",
  "email": "student@example.com"
}
```

Errors:

401 Unauthorized: Missing, invalid or expired session.


## CONVERSATION API:

GET /conversations

Purpose: Retrieve the conversations belonging to the authenticated user.

Response: 200 OK

```json
{
  "conversations": [
    {
      "conversation_id": "...",
      "title": "Exam regulations",
      "created_at": 1797256800
    }
  ]
}
```

Errors:

401 Unauthorized: Missing, invalid or expired session.


GET /conversations/{conversation_id}

Purpose: Retrieve a specific conversation and its saved messages.

Response: 200 OK

```json
{
  "conversation_id": "...",
  "title": "Exam regulations",
  "created_at": 1797256800,
  "messages": [
    {
      "message_id": 1,
      "question": "What are the exam regulations?",
      "answer": "According to the academic regulations...",
      "citations": [],
      "created_at": 1797256800
    }
  ]
}
```

Errors:

401 Unauthorized: Missing, invalid or expired session.
404 Not Found: Conversation does not exist or belongs to another user.

All timestamps are stored as Unix timestamps.

Conversation history stores previous questions and answers.
Previous messages are not currently passed to the LLM as context.

Frontend requests must include credentials to allow the
browser to send and receive session cookies.

The frontend is served through Nginx on port 3000.
Requests to /auth/*, /chat and /conversations are
forwarded to the Chat service.

## SERVICE HEALTH ENDPOINTS

Chat, Retrieval and Indexing expose a readiness endpoint:

GET /health

Request: No body.

Response: 200 OK

```json
{
  "status": "ok",
  "service": "chat-service"
}
```

The service field identifies the corresponding service:
chat-service, retrieval-service or indexing-service.

Response: 503 Service Unavailable

Readiness conditions:

- Chat: LLM configuration is present and Retrieval is healthy.
- Retrieval: Embedding model and Qdrant client are
  initialized, and the  `marp_chunks_v2` collection exists.
- Indexing: Resources are initialized and the RabbitMQ
  consumer is registered and ready.

Chat and Retrieval return an error detail when unavailable.
Indexing returns a status of "unavailable".

Docker Compose periodically checks these endpoints
to monitor service readiness.

Limitations:
- Chat's health endpoint validates LLM configuration
  but does not verify OpenRouter availability.
- Indexing does not continuously verify dependency connectivity.
- Readiness does not guarantee end-to-end RAG correctness.

## EXTRACTION SERVICE HEALTH ENDPOINT

GET /health
Purpose: Check whether the Extraction service is running.

Request: No body.

Response: 200 OK

{
  "status": "ok",
  "service": "extraction-service"
}

## INGESTION SERVICE HEALTH ENDPOINT

GET /health

Purpose: Check whether the Ingestion API is running.

Request: No body.

Response: 200 OK

{"status": "ok"}

This endpoint does not verify RabbitMQ connectivity
or Ingestion Worker availability.
