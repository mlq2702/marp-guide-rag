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

The initial CI pipeline has been integrated into develop, while the health endpoints PR is currently pending review.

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

The changes haven't been integrated into develop yet, as the health endpoints PR is still pending review.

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
