# Sprint 2 Plan

## Sprint Goal

The main objective of this sprint is to complete the remaining functionalities of the MARP RAG system, including the two additional features (Authentication and Hybrid Search), alongside improving the reliability and correctness of our existing implementation.

Another objective is to improve how we organise, test and integrate our work throughout the sprint, addressing some of the limitations identified during Sprint 1.

## Feature Breakdown and Priorities

| Task | Priority |
|---|---|
| CI pipeline and automated testing | High |
| Service health monitoring and reliability | High |
| Authentication and session management | High |
| Hybrid Search (dense and BM25 retrieval) | High |
| Weighted score fusion | High |
| Frontend implementation | High |
| Extension of the event-driven architecture | High |
| Answer and citation correctness | High |
| Logging and error handling | Medium |
| Technical documentation | Medium |

## Timeline and Milestones

### Stage 1 — Development Preparation

Our initial focus will be on organising the sprint backlog, establishing a CI pipeline and addressing reliability issues within our existing services. This should provide a better starting point for the implementation of the additional features.

### Stage 2 — Feature Implementation

The additional features will be developed in parallel. Each team member should implement and test their respective functionalities before integrating them into the main system.

### Stage 3 — System Integration and Verification

Once the main functionalities are implemented, we intend to carry out integration and end-to-end testing. Regarding the RAG system, we will make use of a set of representative questions to evaluate retrieval relevance, answer correctness and citations.

### Stage 4 — Final Preparation

The remaining work will mainly consist of addressing issues identified during testing, updating the technical documentation and preparing the system for the final demonstration and submission.

## Team Responsibilities

| Member | Main responsibilities |
|---|---|
| Marco | Hybrid Search and RAG evaluation |
| Moustafa | Authentication and session management |
| Nazly | Frontend implementation, Extraction reliability and extraction failure handling |
| All members | Service-specific testing, integration, documentation and code reviews, CI coordination |

Responsibilities may be adjusted depending on the progress of each team member. Each team member will remain responsible for maintaining, improving and testing their respective services from Sprint 1.

## Scrum and Development Approach

We intend to make use of GitHub Projects to keep track of our tasks, including their priorities, estimations, assignments and current status.

Regarding development, the idea is to work on separate branches and integrate smaller changes into develop through pull requests, making use of automated tests and code reviews to reduce the risk of introducing regressions.

The detailed Sprint 2 backlog will be maintained in GitHub Projects.

## Definition of Done

A task should be considered complete when:

- Its acceptance criteria are met.
- Relevant unit and integration tests have been implemented and passed.
- CI checks pass successfully.
- The implementation has been reviewed by another team member.
- Relevant documentation has been updated.
- The corresponding commits and pull requests are associated with the task.

## Final System Acceptance Criteria

- Both additional features are implemented and documented.
- The system can be started using Docker Compose.
- Services communicate through network protocols.
- At least five event types are implemented.
- At least 90% of answers in the question catalogue contain correct citations.
- The system provides an appropriate fallback when no suitable source is found.
- Automated testing and Scrum evidence are available in the repository.