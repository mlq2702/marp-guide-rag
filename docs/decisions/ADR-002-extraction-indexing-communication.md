STATUS: Accepted

CONTEXT: Define how Extraction and Indexing communicate and exchange extracted document content.

ALTERNATIVES CONSIDERED:
We considered using a REST API or shared file storage to transfer extracted content between both services.

DECISION:
Extraction will store the extracted document content in its own persistent storage and notify Indexing through an asynchronous event when new content is available.

Indexing will receive the notification and request the corresponding text and metadata through Extraction's REST API.

The specific message broker and event schemas will be selected and documented separately.

RATIONALE:
We chose REST to keep Extraction responsible for its own data without requiring Indexing to access its internal storage. This also allows Extraction's storage implementation to change without directly affecting Indexing.

Asynchronous notifications allow Indexing to begin processing when content becomes available, without requiring Extraction to wait for indexing to finish.

CONSEQUENCES:
This approach provides clearer service boundaries, but introduces an additional network request and requires retry handling when Extraction is unavailable.
