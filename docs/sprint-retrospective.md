# Sprint 1 Retrospective

## What Went Well

- Defining service responsibilities, API contracts and event schemas before implementation made integration easier.
- Centralising RabbitMQ configuration in `definitions.json` helped keep communication consistent across services.
- Using separate Git branches allowed services to be developed independently.
- The complete RAG pipeline was successfully integrated and tested using real MARP documents.

## What Could Have Gone Better

- Limited team coordination during the early stages slowed progress.
- Docker builds took considerable time due to machine learning dependencies.
- Basic word-based chunking sometimes affected retrieval relevance and citation accuracy.
- Work distribution could've been improved to make it more even.

## Improvements for the Next Sprint

- Establish clearer communication expectations and more frequent progress updates.
- Integrate and test services earlier instead of leaving most integration work until the end.
- Improve document chunking and citation accuracy.
- Introduce automated integration tests to detect compatibility issues earlier.

## Conclusion

Sprint 1 achieved its main objective of delivering a functional microservices-based RAG prototype. The experience highlighted the importance of defining communication contracts early and following them correctly can provide fluent integration with few debugging issues. While also showing the need for proactive team coordination and availability.