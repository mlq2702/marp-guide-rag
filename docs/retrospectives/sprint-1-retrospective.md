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

## Further Reflection on Sprint 1

Looking back at our first sprint, something that went well was how we divided the main functionalities of the RAG system into separate services, getting them to communicate through HTTP and RabbitMQ. We also managed to run the system through Docker Compose and document some of our implementation decisions through ADRs.

However, most of our verification was done towards the end of the sprint, with some services lacking automated tests and health endpoints. Moreover, we could have made better use of GitHub Projects by having clearer task assignments, estimations and a more detailed backlog.

Regarding the additional features, we hadn't gone into enough detail about their implementation or how we would verify their functionality. We also noticed that retrieving relevant document chunks didn't necessarily mean that the generated answers and citations were correct.

## Action Items for Sprint 2

### 1. Introduce testing throughout development

Rather than leaving testing until the end of the sprint, we intend to implement tests alongside each functionality and make use of CI to identify possible regressions.

- **Owner:** Marco (CI setup) and each service owner.
- **Deadline:** Before final system integration.
- **Success criteria:** Automated CI, health endpoints, functional tests and integration tests.

### 2. Improve team coordination and integration

We intend to make better use of GitHub Projects and integrate smaller changes more frequently through pull requests and code reviews.

- **Proposed owners:** All team members.
- **Deadline:** Throughout Sprint 2.
- **Success criteria:** Updated backlog with estimations, regular contributions and reviewed pull requests.

### 3. Improve feature design and verification

Before implementing the additional features, we intend to document their design and expected behaviour. We also want to prepare a set of questions to evaluate the correctness of our RAG system.

- **Proposed owners:** Marco, Moustafa and Nazly.
- **Deadline:** Feature design before implementation, verification before final system evaluation.
- **Success criteria:** Documented feature designs, both additional features implemented and at least 90% citation correctness in our question catalogue.

Proposed responsibilities and deadlines are subject to team confirmation.