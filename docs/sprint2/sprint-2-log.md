# Sprint 2 Log

## 8–9 December 2026

### Marco

#### Work completed

Initially, I worked on organising the Sprint 2 backlog in GitHub Projects, adding tasks alongside their priorities and estimations. Then, I implemented the initial CI pipeline using the existing tests from Extraction.

Following that, I implemented the health endpoints for Chat, Retrieval and Indexing, adding tests alongside each implementation and gradually incorporating them into the CI pipeline.

I also updated the API contracts, Sprint 1 retrospective and Sprint 2 plan.

#### Issues encountered

While setting up the CI pipeline for Retrieval, one of the executions failed because I had named a requirements file incorrectly. Although the tests worked locally, GitHub Actions couldn't install the dependencies. After correcting the file name, the tests passed in CI as well.

Another issue came about while building the Docker images for Indexing and Retrieval. Docker Desktop crashed while installing the dependencies for both services. Since we weren't making use of GPU acceleration, I decided to install the CPU-only version of PyTorch instead. After recovering Docker and making this change, both images were built successfully.

#### Current progress

So far, all 30 automated tests (13 of them added during this sprint) have passed, and the health endpoints have been verified through Docker. However, further testing regarding the actual functionality of each service and their integration is still needed.

The initial CI pipeline has been integrated into develop.

Related issues:

- #17 - Sprint 1 Retrospective
- #18 - Sprint 2 Planning and Backlog
- #21 - Implement Service Health Endpoints

## 10 December 2026

### Marco

#### Work completed

Initially, I worked on improving the error handling of the Indexing service. I added a way to reject invalid events and retry failed indexing operations without continuously requeuing the same event. Alongside this implementation, I added five unit test cases to verify the behaviour of the consumer under different scenarios.

Then, I made some changes to the Docker Compose configuration. These included adding a healthcheck for RabbitMQ, making Indexing wait until its dependencies were ready (where healthchecks were available) and adding a restart policy for the service.

Finally, I improved the logging of Chat, Retrieval and Indexing using Python's logging module. After running the existing tests again, I rebuilt the Docker images and made a request to the Chat service to verify that the logs were being displayed as expected.

#### Issues encountered

When I was verifying the logs from Chat, I noticed that one of the messages wasn't being displayed. Initially, I thought there was something wrong with its implementation. However, after checking the logs over a longer period, I realised that generating the answer had taken approximately 122 seconds, meaning that the first message was already outside the two-minute window I was checking.

This also made me realise that the interaction with the external LLM provider could potentially be a bottleneck in our system, but I think further measurements would be needed to confirm this.

#### Current progress

So far, all 35 automated tests (18 of them added during this sprint) have passed. The changes regarding Indexing reliability and service logging have also been verified through Docker, although recovery from an actual RabbitMQ failure hasn't been tested yet.

The next step will be to work on the design and implementation of Hybrid Search, alongside its corresponding tests.

Related issues:

- #22 - Improve Service Logging
- #23 - Establish Continuous Integration Pipeline (progress made)


## 11 December 2026

### Marco

#### Work completed

First, I worked on evaluating the existing chunking
strategy and found that approximately 27% of the generated
chunks exceeded the embedding model's token limit.

Then an implementation of different preprocessing and
chunking strategies was done, adding unit tests alongside their
implementation. Also, a catalogue of questions
with their corresponding expected evidence to compare the
retrieval effectiveness of each strategy was created.

#### Issues encountered

Although the new chunking strategies prevented truncation,
the retrieval results did not necessarily improve.

While investigating the questions that failed, I also
noticed that one of them had retrieved the correct
information from a different document than the one specified
in the evaluation catalogue. I added this alternative source
to a revised catalogue and re-evaluated the previous results.

#### Current progress

All 25 Indexing unit tests have passed locally. The
sentence-aware strategy has also been verified against
the original corpus, producing 981 chunks without exceeding
the model's token limit.

The experimental findings have been documented in
[Chunking Evaluation](chunking-evaluation.md).

The new chunking strategies have not yet been integrated
into the Indexing pipeline. The final strategy will be
selected after evaluating Hybrid Search.

Related issues:

- #42 - Improve Chunking Strategy and Validate Embedding Token Limits


## 11-12 December 2026

### Moustafa

#### Work completed

Initially, I worked on reviewing and simplifying the Ingestion service based on the feedback received during the first presentation. I removed unnecessary code and improved the service logging using Python's logging module.

Following that, I removed the separate outbox implementation and moved the publishing information into the existing documents table. This reduced the overall amount of code while keeping the ability to retry failed publishing operations.

I also added nine automated tests covering PDF discovery, document storage, duplicate prevention, event publishing, failure recovery and database migration. These tests were incorporated into the existing CI pipeline.

Finally, I rebuilt the Ingestion Docker image and verified its communication with RabbitMQ.

#### Issues encountered

While removing the outbox, I noticed that the existing database contained 18 pending events. To avoid losing these events, I implemented a migration function and tested it using a database backup. All 19 documents and 18 pending events were successfully preserved.

Another issue occurred during RabbitMQ integration testing because the temporary queue configuration was not supported by the installed version of RabbitMQ. After changing the test queue to a durable queue, the integration test passed.

#### Current progress

So far, all nine automated Ingestion tests have passed locally and through the CI pipeline. The updated Ingestion service has also been verified through Docker, successfully publishing 18 document discovery events to RabbitMQ.

The changes have been pushed to sprint2/ingestion-cleanup but have not yet been integrated into develop.

The next step will be to work on the design and implementation of user authentication and session management, alongside the corresponding tests.

Related issues:

- #22 - Improve Service Logging (progress made)
- #23 - Establish Continuous Integration Pipeline (progress made)
- #33 - Review and simplify Ingestion code
- #34 - Review the Ingestion outbox and RabbitMQ publishing


## 12 December 2026

### Marco

#### Work completed

Initially, I worked on introducing integration testing into our existing CI pipeline. So, an isolated Docker Compose configuration for Qdrant and implemented a test to verify retrieval ranking, result limits and source metadata was created. The integration testing pipeline was subsequently approved and merged into develop through PR #44.

Following that, I implemented BM25, paginated retrieval of indexed chunks, score normalisation and weighted fusion. Alongside these implementations, I added unit tests and an integration test to verify that lexical retrieval could change the original dense ranking.

Then, I extended the existing retrieval evaluation script to compare dense and hybrid search using the original and sentence-aware chunking strategies. Based on those results, I integrated sentence-aware chunking into Indexing and created a versioned Qdrant collection. I also implemented a migration script that allowed me to reindex all 18 existing document versions without modifying the original collection.

#### Issues encountered

During the retrieval evaluation, I noticed that Hybrid Search was taking approximately 20 to 22 seconds per query. This seemed to be a significant limitation of retrieving the complete indexed corpus for BM25. But, further investigation showed that requests to Qdrant through localhost were consistently taking approximately two seconds. After switching to 127.0.0.1, the median retrieval latency of the selected configuration decreased to 187.41 ms.

Another unexpected issue was that Hybrid Search did not improve the overall retrieval success rate. Although it recovered evidence that dense search missed in one question, it also displaced relevant evidence in another. Based on this I decided to retain equal fusion weights rather than repeatedly adjust them against the existing evaluation catalogue.

#### Current progress

The new Indexing and Retrieval implementations have passed 26 Indexing unit tests, 14 Retrieval unit tests and two integration tests and the corresponding CI executions have also passed.

All 18 document versions were migrated successfully, resulting in 981 chunks, none of which exceed the embedding model's token limit.

The actual Retrieval implementation reproduced the experimental results of 11/13 answerable questions and 8/10 evaluation questions.

Further work is required regarding answer generation, citation accuracy, fallback behaviour and end-to-end testing.

Related issues:

- #20 - Hybrid Search Design
- #23 - Establish Continuous Integration Pipeline
- #25 - BM25 Search
- #26 - Weighted Fusion
- #42 - Improve Chunking Strategy and Validate Embedding Token Limits

## 13 December 2026

### Marco

#### Work completed

Initially, I worked on investigating whether increasing the
number of retrieved chunks could improve the retrieval
results obtained yesterday. For this, I compared four different
retrieval limits (5, 10, 15 and 20) and found that increasing
the limit to 10 recovered the missing evidence for both
questions that had previously failed.

Following that, the Chat service was changed to request ten
chunks and improved the answer generation prompt, particularly
regarding academic year selection and the use of citations.

Then, I implemented a separate module for validating source
references, removing duplicate citations and maintaining
the correspondence between inline references and the returned
citation list. Moreover, I improved the fallback behaviour and
added tests alongside these implementations.

Finally, several test were conducted using the actual Chat,
Retrieval, Qdrant and OpenRouter services, documented the
answer generation strategy and updated the API contracts.

Later in the day, I prepared a separate evaluation catalogue
of 15 questions and implemented a script to evaluate the
actual question-answering pipeline. I compared retrieval
limits of 10 and 20 and investigated query decomposition
as a potential alternative.

#### Issues encountered

While conducting the initial tests, I noticed that although
the citations were being constructed from the correct source
metadata, the LLM did not necessarily associate every
statement with its corresponding source page.

Another issue came about when checking the OpenRouter
activity and some feedback. I realised that our existing model configuration
(openrouter/free) had resulted in four different models
being used across six requests. So, to improve reproducibility,
I decided to configure a specific model and add logging
to identify both the requested and actual model used.

During the fixed-model tests, one request also failed due
to an SSL error. The Chat service returned HTTP 503 as
expected, and the subsequent three requests were successful.

Although both configurations (k=10 and k=20) achieved 10/12 expected
citation matches, increasing the retrieval limit improved
some responses while introducing new citation errors.
Therefore, I decided to retain the original limit of ten
chunks.

#### Current progress

Hybrid Search has been integrated into the develop branch.

Increasing the retrieval limit to ten improved evidence
retrieval success from 11/13 to 13/13 on the existing
question catalogue without modifying the indexing pipeline.

All 17 Chat automated tests have passed locally, and the
CI executions for the initial Chat implementation commits
have also passed.

The fallback behaviour has been verified using an
out-of-scope question for which Retrieval still returned
ten chunks.

The implementation and preliminary evaluation results
have been documented in [Answer Generation](answer-generation.md).

Further testing is still needed to evaluate semantic
citation accuracy against an independent question catalogue.

The question-answering evaluation has been completed and
documented in [Final Evaluation](answer-final-evaluation.md).
All 15 HTTP requests succeeded in both configurations,
and all three insufficient-evidence questions were
handled correctly.

Related issues:

- #27 - Answer Generation and Citations


## 14 December 2026

### Marco

#### Work completed

I continued working on the CI pipeline by integrating
the latest changes from develop, including the updated
RabbitMQ integration testing infrastructure.

Also introduced automated Python linting using Ruff
and implemented two additional integration tests to
verify Indexing persistence in Qdrant and HTTP
communication between Chat and Retrieval.

Finally, I documented the CI pipeline and added a
workflow status badge to the README.

#### Issues encountered

When merging the latest changes from develop, a minor
conflict occurred in the CI workflow because both
branches had added Ingestion to the integration job
dependencies, but aside from that, nothing else.

#### Current progress

All five integration tests have passed locally, as have
the updated Ingestion and Extraction test suites and
the Ruff checks.

The CI implementation is ready for final workflow
verification and peer review.

Full system integration and end-to-end testing remain
pending.

Related issues:

- #23 - Establish Continuous Integration Pipeline
- #29 - End-to-End Testing

## 13-14 December 2026

### Moustafa

#### Work completed

Initially, I synchronised the discovery event branch with
develop and resolved the documentation conflict caused by
the addition of the extraction failure event.

Following that, I continued implementing user authentication
within the Chat service, using SQLite for storage and Argon2id
for password hashing.

I implemented registration, login, cookie-based sessions,
logout and session expiration. I also protected the Chat
endpoint and added private conversation history with
ownership checks.

I added 16 automated authentication tests and adapted the
existing Chat tests and evaluation script to support
authenticated requests.

Finally, I configured CORS for frontend communication,
added persistent Docker storage and updated the API
contracts and authentication documentation.

#### Issues encountered

Five existing Chat tests initially failed because the
Chat endpoint now requires authentication. I resolved
this by adding authenticated test sessions and updating
the response assertions to include the conversation ID.

#### Current progress

All 33 automated Chat tests have passed locally,
including 16 new authentication tests.

CORS testing confirmed that trusted frontend requests
are accepted and untrusted origins are rejected.

Docker testing confirmed that user accounts and sessions
remain available after container recreation.

All 12 CI checks for the discovery event pull request
have also passed.

Frontend integration, final end-to-end testing and
authentication CI verification remain pending.

Related issues:

- #19 - Authentication Design
- #28 - Extend Event-Driven Architecture to 5+ Events
- #35 - Implement user authentication
- #36 - Test authentication and user sessions

## 12-13 December 2026

### Moustafa

#### Work completed

My Ingestion improvements were  merged into develop through PR #50.

Following that, I documented the design for cookie-based authentication and started implementing the user database and secure password hashing.

I then worked on extending the event-driven architecture by introducing DocumentDiscoveryRequested. This replaced the existing FastAPI background task with a RabbitMQ queue, allowing discovery requests to remain queued until the Ingestion worker is available.

I added the consumer, updated the existing publisher and configured Docker Compose to run the worker. I also added seven unit tests and a RabbitMQ integration test to the existing testing pipeline.

Finally, I updated the event schemas, architecture diagram and API contracts.

#### Issues encountered

The discovery process needed to handle failed jobs without losing requests. I implemented message acknowledgements and requeuing for failed jobs, while reusing the existing document registry to prevent unnecessary duplicate publishing.

#### Current progress

All 16 Ingestion unit tests and three integration tests have passed locally.

Docker testing confirmed that a queued discovery request was successfully consumed, resulting in 18 discovered PDFs and 18 published DocumentDiscovered events with no publishing failures.

The automated RabbitMQ integration test also verified duplicate prevention during repeated discovery requests.

The new event implementation is ready for CI verification and peer review. Failed jobs can be retried, although a maximum retry limit has not been implemented.

The next step is to continue user authentication and session management.

Related issues:

- #19 - Authentication design
- #28 - Extend Event-Driven Architecture to 5+ Events
- #35 - Implement user authentication (progress made)

## 14-15 December 2026

### Marco

#### Work completed

Following the approval and integration of the CI pipeline through PR #56, I configured branch protection rules to require peer review and successful CI checks before merging changes.

Once Authentication and Frontend were integrated into develop (by my teammates), I started verifying the complete system.

For this, I created a separate Docker Compose environment with empty persistent volumes to ensure that previously processed documents were not being used during the end-to-end testing.

Authentication was also tested with session isolation and conversation ownership using two different user accounts. I also verified the complete document processing pipeline, answer generation through the Frontend, citation links and fallback behaviour.

Additionally, I introduced a document with an unavailable URL to verify that extraction failures were properly communicated to Ingestion through RabbitMQ.

Following the tests, I saved the verification scripts and their original results in the repository so that the tests could be reproduced.

Finally, I updated the related documentation to reflect the final implementation. I also reviewed the existing event schemas and logging across the services.

#### Issues encountered

Although the answer generated during the Frontend testing contained both expected citations, some additional citations were not entirely relevant to the question. Although this was already documented in the limitations found during the previous answer evaluation.

Another aspect that needed to be addressed was that Authentication had been implemented within Chat rather than as an independent microservice, as initially planned. I documented the advantages and disadvantages of this approach in ADR-007.

Regarding logging, I noticed that not all services followed the same logging format, although application logs were available through Docker Compose.

#### Current progress

All nine containers started successfully in the isolated environment.

All 18 discovered MARP documents were successfully processed and indexed, resulting in 987 chunks in Qdrant, with no missing or unexpected documents.

The authentication and session isolation checks passed, as did the extraction failure test. The failed document was correctly recorded in Ingestion without affecting the existing indexed chunks.

All five event types were verified.

The E2E testing results and reproduction instructions have been documented in [End-to-End Testing](end-to-end-testing.md).

The main implementation and functional testing are now complete. 

The remaining work consists of finalising the Scrum documentation. 

Related issues:

- #22 - Improve Service Logging
- #23 - Establish Continuous Integration Pipeline
- #27 - Answer Generation and Citations
- #29 - End-to-End Testing

## 10 December 2026

### Nazly

I worked on reviewing and improving the existing Extraction service. I corrected the PDF test fixture and
pytest configuration and added a test to verify the database behaviour when storing empty pages.

## 11 December 2026

I enabled foreign key enforcement in SQLite and added corresponding tests to verify database integrity. I also extended the automated test coverage to include PDF downloading, extraction and blank
PDF pages. I then updated the Extraction health endpoint documentation. These improvements were reviewed and merged into develop through PR #51.

I worked on extending the event-driven architecture by introducing DocumentExtractionFailed. I implemented retry handling within the Extraction consumer and
 added a corresponding consumer within Ingestion to update the document status when extraction fails.


##12 December 2026

I configured the RabbitMQ routing key and queue, updated the event schemas and added three automated tests covering extraction failure handling.

#### Issues encountered

While extending the Extraction test suite, I encountered issues with the existing PDF test fixture and pytest configuration. I corrected both before
continuing with the additional tests. Another issue was preventing failed extraction operations from being continuously requeued. I addressed this by using RabbitMQ's redelivery information to
distinguish between the initial attempt and a repeated failure.

I also implemented publisher confirmations to ensure that the original message was acknowledged only after the failure event had been successfully published.

## 13 December 2026

All 28 Extraction automated tests have passed locally.

Docker testing confirmed that a failed document download resulted in a retry followed by the publication of DocumentExtractionFailed. The event was
successfully consumed by Ingestion, and the corresponding document status was updated in the SQLite database.
Both implementations have been integrated into develop through PR #51 and PR #55. The next step is to design and implement the frontend and integrate it with the existing backend services.

Related issues:

#49 - Extraction service improvements
#52 - Implement DocumentExtractionFailed event
#28 - Extend Event-Driven Architecture to 5+ Events


## 14 December 2026

Initially, I worked on designing and implementing the frontend using HTML, CSS and JavaScript. These technologies were selected to keep the frontend lightweight and avoid
unnecessary framework dependencies.

I implemented the authentication interface, including registration, login, logout and session persistence, alongside integration with the existing authentication endpoints. I implemented the chat
interface, including suggested questions, new conversations, conversation history and AI-generated answers with clickable citations. I also added loading indicators, error handling and a
responsive layout with a collapsible sidebar for mobile devices. Then, I configured Nginx as a reverse proxy for communication with the Chat service and integrated the frontend into Docker Compose.
I incorporated Lancaster University branding and manually tested the frontend against the integrated backend services.

#### Issues encountered

Initially, authentication requests returned HTTP 404. After investigating the available endpoints within the Chat service, I realised that my frontend branch did not contain the
latest authentication implementation. I resolved this by merging develop into my branch and rebuilding the Docker containers.

Another issue occurred when the chatbot consistently returned insufficient-evidence responses. After checking the Retrieval logs and Qdrant collection, I discovered that
no documents had been indexed in my local environment. I triggered document discovery and verified that 987 chunks had been indexed. the Chat service returned HTTP 503 despite successfully retrieving chunks. Further investigation revealed that OpenRouter was rejecting the configured API key with HTTP 401. I resolved this by configuring a valid local API key and using the same model configuration as the rest of the team.


The frontend has been successfully integrated with the authentication and question-answering services.
Manual testing confirmed that registration, login, logout, session persistence, conversation history and answer generation worked as expected.

Citation links were also verified to open the corresponding PDF pages, and the responsive layout was tested using browser developer tools. The frontend has been reviewed, approved and merge into develop through PR #58.

Full system integration testing and final documentation remain pending.

Related issues:

- #29 - End-to-End Testing