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