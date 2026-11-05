STATUS: Accepted

CONTEXT: Select a message broker to support asynchronous communication between MARP-Guide's microservices.

ALTERNATIVES CONSIDERED:
We considered RabbitMQ, Apache Kafka and Redis Pub/Sub.

DECISION:
We selected RabbitMQ to manage asynchronous communication between our microservices.

RATIONALE:
RabbitMQ provides message queues, acknowledgements and flexible message routing without the additional complexity of Kafka, which is more suited to high-throughput event streaming.

Redis Pub/Sub is simpler, but does not persist messages by default, meaning messages may be lost if consumers are unavailable. RabbitMQ offers a better balance of reliability and complexity for our system's asynchronous communication requirements.

CONSEQUENCES:
RabbitMQ introduces another component to deploy and maintain. We must configure message persistence, acknowledgements and retry handling to avoid losing work, while ensuring safely handling of duplicate messages.
