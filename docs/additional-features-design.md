
# Additional Features Design

## Tier 2 - Hybrid Search

Related issues: #20, #25, #26, #42

### A. Feature description

At the start of Sprint 2, the Retrieval service relied
exclusively on semantic similarity. During the chunking experiments, we found that
some relevant chunks were not retrieved despite containing
the information required to answer the question.

So, Hybrid Search aims to address this limitation by combining
dense retrieval with lexical retrieval using BM25.

#### User stories and acceptance criteria

**User story 1**

A student wants to find regulations containing specific
terms so that they can retrieve precise information.

Acceptance criteria:

- BM25 ranks indexed chunks according to lexical relevance.
- Chunks without matching query terms receive no BM25 score.

**User story 2**

As a student, I want the chatbot to understand both the meaning
and wording of my questions so that I receive more relevant
information.

Acceptance criteria:

- Dense and BM25 scores are normalised and combined.
- The requested number of results is returned in descending
  order of combined relevance, where enough candidates exist.
- Document and page metadata are preserved.

### B. Architecture

Hybrid Search will be implemented within the existing Retrieval
service without introducing any additional microservices.

The rationale and trade-offs of integrating Authentication
within Chat rather than introducing an independent service
are documented in
[ADR-007](decisions/ADR-007-authentication-service-boundary.md).

```mermaid
flowchart TD
    I[Indexing] -->|Store embeddings and text| Q[(Qdrant)]
    C[Chat] -->|HTTP POST /search| R

    subgraph R[Retrieval Service]
        D[Dense Search]
        B[BM25 Search]
        D --> N[Score Normalisation]
        B --> N
        N --> F[Weighted Fusion]
        F --> T[Top K Results]
    end

    Q -->|Vector search results| D
    Q -->|Chunk payloads| B
    T -->|HTTP response| C
```

Indexing will remain responsible for preparing and storing
the searchable document representations, while Retrieval
will continue performing read operations.

### C. Interfaces

The existing POST /search endpoint will be retained.

Although GET would also be suitable since the search operation
does not modify the indexed documents, we chose POST to send
natural language queries and search parameters through a
structured JSON request body.

This also makes it more convenient to extend the request with
additional search parameters, such as filters or fusion weights,
without including the query text in the URL.

One disadvantage of this approach is that POST does not benefit
from conventional HTTP caching as easily as GET.

The request and response structures will remain unchanged.
However, the returned score will represent combined relevance
rather than cosine similarity alone.

No additional events or changes to the Qdrant payload structure
are required for this feature.

### D. Technical approach

Dense retrieval will continue using the existing embedding
model and cosine similarity.

For lexical retrieval, the Retrieval service will obtain
indexed chunk texts from Qdrant using its scroll operation
and calculate BM25 scores.

Both methods will initially return up to 20 candidates.
The scores will be normalised relative to the maximum
positive score of their respective candidate sets.

Candidates without a positive score or absent from one
of the result sets will receive zero for that method.

The initial fusion weights will be:

- Dense retrieval: 0.5
- BM25: 0.5

The combined score will be calculated as:

Hybrid score = 0.5 * normalised dense score + 0.5 * normalised BM25 score

The candidates will then be ranked using their combined
scores, returning the requested top-k results.

We considered introducing a separate search engine, but
decided against it due to the relatively small corpus and
the additional deployment and synchronisation complexity.


### E. Implementation plan

| Task | Issue | Owner | Estimate |
|---|---|---|---:|
| Hybrid Search design | #20 | Marco | 0.25 days |
| BM25 implementation and testing | #25 | Marco | 0.5 days |
| Weighted fusion and testing | #26 | Marco | 0.5 days |
| Comparative retrieval evaluation | #25, #26 | Marco | 0.25 days |
| Final chunking selection and integration | #42 | Marco | 0.5 days |

### F. Verification

Unit tests will be added to verify BM25 scoring, score
normalisation and weighted fusion.

Dense and hybrid retrieval will be compared using the same
corpus, embedding model and evidence catalogue.

The main evaluation criterion will be the number of questions
for which all expected evidence is recovered within the
first five results.

We will also verify that the existing search endpoint remains
compatible with Chat and that citation metadata is preserved.

The final system will be evaluated using independent demo
questions to assess answer correctness and citation quality.


### G. Implementation outcome

Hybrid Search has been implemented within the existing Retrieval
service, without introducing additional microservices or databases.

The implementation includes:

- `bm25.py`: Lexical scoring and candidate ranking.
- `vector_store.py`: Paginated retrieval of indexed chunk payloads.
- `fusion.py`: Score normalisation and weighted fusion.
- `retriever.py`: Coordination of dense and lexical retrieval.

The existing API request and response structures have been preserved.

Following the comparative evaluation, sentence-aware chunking
with preprocessing was selected and integrated into Indexing.
Both services now use the `marp_chunks_v2` collection.

All 14 Retrieval unit tests, 26 Indexing unit tests and two
integration tests passed. The corresponding CI executions
also passed.

The selected configuration recovered all required evidence for
11 out of 13 answerable questions, with a median retrieval
latency of 187.41 ms in the local evaluation.

Full Docker deployment and independent evaluation of answer
correctness and citation accuracy remain pending.

## Tier 1 - User Authentication and Session Management

Related issues: #19, #35, #36

### A. Feature description

The aim is to allow users to register, log in and access their own conversations using cookie-based authentication.

#### User stories and acceptance criteria

**User story 1**

As a student, I want to create an account and log in securely.

- Users can register and log in.
- Passwords are securely hashed.
- Duplicate accounts and incorrect credentials are rejected.

**User story 2**

As a student, I want to remain logged in while using the chatbot.

- A session cookie is created after login.
- Invalid and expired sessions are rejected.
- Logging out invalidates the session.

**User story 3**

As a student, I want to keep my conversations private.

- Conversations are linked to individual accounts.
- Users cannot access other users' conversations.

### B. Architecture

Authentication will be implemented within the existing Chat service. SQLite will store user accounts, sessions and conversations.

```mermaid
flowchart TD
    F[Frontend] <-->|Cookie-based requests| C[Chat Service]
    C --> A[Authentication and Sessions]
    A --> DB[(SQLite)]
    C --> DB
    C --> R[Retrieval Service]
    C --> L[LLM Provider]
```

The existing Retrieval and answer generation logic will remain unchanged.

### C. Interfaces

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /auth/register | Register an account |
| POST | /auth/login | Log in |
| POST | /auth/logout | Log out |
| GET | /auth/me | Check the current user |
| GET | /conversations | Retrieve user conversations |
| GET | /conversations/{id} | Retrieve a conversation |

The existing POST /chat endpoint will require authentication and accept an optional conversation ID. Its answer and citations fields will be preserved.

Invalid sessions will return 401, and attempts to access another user's conversation will return 404.

No additional RabbitMQ events are required for this feature.

### D. Technical approach

Passwords will be hashed using Argon2id. After login, a random session token will be generated, stored as a hash in SQLite and returned to the browser through a cookie.

Cookies will use HttpOnly, SameSite=Lax and Secure when HTTPS is enabled. Sessions will initially expire after 24 hours. Trusted origin checks will protect state-changing requests against CSRF.

The frontend will include cookies in authenticated requests, with CORS restricted to trusted origins where necessary.

The database will contain four tables:

| Table | Stored information |
|---|---|
| users | User ID, email and password hash |
| sessions | Token hash, user ID and expiry |
| conversations | Conversation ID and user ID |
| messages | Conversation ID, questions, answers and citations |

JWT authentication was considered as an alternative. Server-side sessions were selected because they simplify logout, session invalidation and access control.

### E. Implementation plan

| Stage | Task | Owner | Issue |
|---|---|---|---|
| 1 | Design authentication and session management | Moustafa, Marco | #19 |
| 2 | Implement account registration and secure login | Moustafa | #35 |
| 3 | Implement cookie-based sessions and logout | Moustafa | #35 |
| 4 | Protect chat endpoints and isolate user conversations | Moustafa | #35 |
| 5 | Integrate authentication with the frontend | Moustafa, Nazly | #35 |
| 6 | Test authentication, security and session management | Moustafa | #36 |

Each stage will be verified before moving to the next. The completed implementation will undergo automated testing, CI checks and peer review before merging into develop.

### F. Verification

Automated tests will cover:

- Registration and password hashing.
- Successful and unsuccessful login attempts.
- Invalid and expired sessions.
- Logout and session invalidation.
- Conversation isolation between users.
- Rejection of unauthorised requests and untrusted origins.

Tests will be integrated into CI, followed by Docker and frontend integration testing.

### G. Implementation outcome

Authentication and session management have been implemented
within the existing Chat service without introducing
additional microservices.

The implementation includes:

- `auth_storage.py`: SQLite storage for users, sessions,
  conversations and messages.
- `auth_security.py`: Argon2id password hashing and secure
  session token generation.
- `auth_routes.py`: Registration, login, logout and
  authenticated user endpoints.
- `main.py`: Protected Chat endpoints, conversation history
  and frontend communication through CORS.

User sessions expire after 24 hours. Passwords and session
tokens are stored as hashes rather than their original values.

Conversations are linked to individual user accounts.
Ownership checks prevent users from accessing or adding
messages to another user's conversation.

Docker Compose has been updated with a persistent volume
to preserve accounts, sessions and conversation history.

### H. Verification results

All 16 authentication tests and 17 existing Chat tests
passed locally, giving a total of 33 passing automated tests.

Additional manual checks verified trusted frontend origins,
cookie communication and rejection of untrusted origins.

Docker testing confirmed successful registration, login,
logout and persistence of accounts and sessions after
container recreation.

The existing Chat evaluation script has also been updated
to authenticate before submitting questions.

Subsequent end-to-end verification confirmed authenticated
Chat requests, conversation isolation, session invalidation
and frontend integration.

See [End-to-End Testing](sprint2/end-to-end-testing.md) for the
recorded scenarios and results.

### I. Current limitations

- Previous conversation messages are stored but are not
  currently provided to the LLM as context.
- Login rate limiting has not been implemented.
- HTTPS deployments require secure cookies to be enabled.

