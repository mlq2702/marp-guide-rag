# Sprint 2 Review

## Sprint Goal

The main goal of Sprint 2 was to extend the functionalities developed in Sprint 1 while improving the quality and reliability of the application.

Besides the implementation of two additional features, Authentication and Hybrid Search, we wanted to reach a point where the whole system could be deployed and used without having to configure or execute it's services individually.

## The Improvements

Compared to the previous increment, MARP-Guide now can be accessed through a web interface where users can create accounts, ask questions, access the original MARP sources and retrieve their previous conversations.

The document processing pipeline has also been extended. Discovery requests are now processed asynchronously, and extraction failures are communicated back to the Ingestion service through RabbitMQ.

Now, as for retrieval, we moved away from relying exclusively on semantic similarity. Dense retrieval is now combined with our own implementation of BM25 through weighted fusion. There were also changes made to the chunking strategy following a sequence pf experiments with different approaches.

Another important addition was the CI pipeline, which allowed us to verify changes before integrating them into the system.

| Delivered functionality | Related PRs |
|---|---|
| Token-aware and sentence-aware chunking | #43, #45 |
| Hybrid Search | #45 |
| Answer grounding and citation validation | #46 |
| Answer evaluation catalogue | #54 |
| Asynchronous document discovery | #53 |
| Extraction failure handling | #55 |
| Continuous integration and additional tests | #56 |
| Authentication and session management | #57 |
| Web frontend | #58 |

## Reviewing the Integrated System

Rather than relying only on the tests performed individually for each service, the integrated application was deployed in a separate Docker Compose environment with empty persistent volumes.

The system started with no documents or embeddings, and it then discovered and processed 18 MARP documents, resulting in 987 indexed chunks. No documents were missing from the vector database.

The following scenarios were also verified:

- Authentication, conversation ownership and isolation between two different users.
- Answer generation through the web interface and navigation to the cited PDF pages.
- Fallback behaviour when the available sources do not support an answer.
- Extraction failure propagation and document status updates.
- Successful deployment of all nine containers.

Further details, including the expected results, actual results and verification scripts, are available in the [End-to-End Testing](end-to-end-testing.md) documentation.

## What Remains/ Possible improvements

The quality of the retrieved evidence and its interpretation by the LLM remain limitations, specially when similar regulations apply to different academic programmes. The results of these experiments have been preserved in the [Final Answer Evaluation](answer-final-evaluation.md).

Logging is available across the services, although the formatting of logs and the propagation of correlation IDs could be more consistent.

These aspects would be considered for further development if the project were to continue.

## Supporting Documentation

- [Architecture Overview](../architecture-overview.md)
- [Additional Features Design](../additional-features-design.md)
- [Continuous Integration](continuous-integration.md)
- [End-to-End Testing](end-to-end-testing.md)
- [Final Answer Evaluation](answer-final-evaluation.md)
- [Sprint 2 Log](sprint-2-log.md)