
# End-to-End Testing

Related issue: #29.

## Test Environment

The final integrated system was tested using develop
commit e003a16, following the integration of the CI,
Authentication, Discovery Event and Frontend changes.

A separate Docker Compose project named marp-e2e was
created with fresh persistent volumes to avoid reusing
previously indexed documents or existing user accounts
(all nine containers started successfully).

## Document Processing

Before starting discovery, both Ingestion and Qdrant
contained zero documents and chunks respectively.

Document discovery was triggered through the Ingestion
API, which returned HTTP 202 and processed the request
asynchronously through RabbitMQ.

| Verification | Expected | Actual | Result |
|---|---|---|---|
| Initial documents | 0 | 0 | Pass |
| Initial chunks | 0 | 0 | Pass |
| Discovery request | HTTP 202 | HTTP 202 | Pass |
| Discovered PDFs | All available PDFs | 18 | Pass |
| Discovery publication failures | 0 | 0 | Pass |
| Indexed documents | 18 | 18 | Pass |
| Indexed chunks | Non-empty | 987 | Pass |
| Missing documents | 0 | 0 | Pass |
| Unexpected documents | 0 | 0 | Pass |

Document completeness was also verified by comparing the
document identifiers returned by Ingestion with those
stored in Qdrant payloads.

## Authentication and Session Isolation

Authentication was verified against the deployed backend
before the final Frontend integration.

Two independent user accounts and HTTP sessions were used.

| Scenario | Expected | Actual | Result |
|---|---|---|---|
| Unauthenticated Chat request | 401 | 401 | Pass |
| User registration | 201 | 201 | Pass |
| User login | 200 | 200 | Pass |
| Authenticated identity | Correct user | Correct user | Pass |
| Authenticated Chat request | 200 | 200 | Pass |
| Owner accesses conversation | 200 | 200 | Pass |
| Cross-user conversation access | 404 | 404 | Pass |
| Cross-user conversation modification | 404 | 404 | Pass |
| Private conversation listing | Isolated | Isolated | Pass |
| Logout | 200 | 200 | Pass |
| Access after logout | 401 | 401 | Pass |
| Reuse of invalidated session token | 401 | 401 | Pass |

## Frontend Verification

The following functionality was manually verified using
the deployed Frontend at http://localhost:3000:

- Account registration and login.
- Answer generation.
- Citation display and navigation to PDF pages.
- Session persistence after refreshing the browser.
- New conversation creation.
- Restoration of previous conversations.
- Logout and subsequent login.
- Conversation history persistence.

### Answerable Question

Question:

What happens if a PhD student fails to receive
confirmation of their PhD status, and are they allowed
to bring someone to their academic appeal meeting?

Expected evidence:

- Postgraduate Research Regulations, PDF page 10.
- Academic Appeals, PDF page 5.

Both expected sources were returned, alongside two
additional citations.

The response correctly identified the right to appeal
and the right to be accompanied by one person.

However, additional references included regulations
specific to integrated PhD programmes and thesis
resubmission. Therefore, semantic citation precision
remains imperfect.

All four citation links opened their corresponding
PDF pages.

### Insufficient Evidence

Question:

What are the opening hours of Lancaster University's
library on Sundays?

Expected: an insufficient-evidence response without
citations.

Actual: "The expected fallback message was displayed,
without unsupported information or citations."

Result: Pass.

## Extraction Failure Scenario

A synthetic document with a deliberately unavailable
PDF URL was registered within the isolated environment.

A DocumentDiscovered event was published through
RabbitMQ using the existing Ingestion publishing code.

| Verification | Expected | Actual | Result |
|---|---|---|---|
| Initial download | HTTP 404 | HTTP 404 | Pass |
| Retry | Second attempt | Second attempt | Pass |
| Failure event | Published and consumed | Confirmed | Pass |
| Document status | extraction_failed | extraction_failed | Pass |
| Valid documents | 18 | 18 | Pass |
| Qdrant chunks | 987 | 987 | Pass |

The failure was successfully propagated to the
Ingestion Worker, without modifying the indexed corpus.

## Event Verification

The five event types were verified through RabbitMQ
bindings, service logs and resulting system state.

| Event | Verification |
|---|---|
| DocumentDiscoveryRequested | Published and consumed |
| DocumentDiscovered | Published and consumed |
| DocumentExtracted | Published and consumed |
| DocumentExtractionFailed | Published and consumed |
| ChunksIndexed | Published and routed |

Following successful indexing, 18 completion events
were present in the indexing.completed queue.

ChunksIndexed currently has no downstream consumer.

## Known Limitations

- Some additional citations are semantically imprecise.
- ChunksIndexed has no downstream consumer.
- External PDF availability and OpenRouter availability
  remain runtime dependencies.
- The fresh deployment produced 987 chunks, compared
  with 981 in the earlier evaluation. The exact reason
  for this difference has not been established.

## Reproducibility and Evidence

The verification scripts and their original execution
results are preserved in [tests/e2e](../../tests/e2e/).

- [Authentication results](../../tests/e2e/results/authentication.txt)
- [Document completeness results](../../tests/e2e/results/document-completeness.txt)
- [Extraction failure results](../../tests/e2e/results/extraction-failure.txt)

These scripts were executed manually against deployed
services and are not part of the automated CI pipeline.

## Conclusion

The integrated system successfully processed documents
from an empty deployment and generated cited answers
through the Frontend.

Authentication, session isolation, conversation
persistence, insufficient-evidence fallback and
extraction failure propagation were also verified.

These end-to-end checks were performed separately
from the automated CI pipeline using real deployed
services and external dependencies.
