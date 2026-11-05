STATUS: Accepted

CONTEXT: Define how Indexing and Retrieval will access the indexed document data stored in the vector database.

ALTERNATIVES CONSIDERED:
We considered allowing both services to access the vector database directly, or having Retrieval request search results through Indexing's REST API.

DECISION:
Indexing and Retrieval will access the same vector database directly. Indexing will be responsible for writing and updating indexed documents, while Retrieval will only perform read operations.

RATIONALE:
Direct database access avoids an additional REST request for every search and allows Indexing to focus on preparing and maintaining indexed documents instead of also handling retrieval requests.

Although using an API through Indexing would provide stronger separation from the database, we considered the additional communication and responsibilities unnecessary for our current architecture.

CONSEQUENCES:
Both services will depend on the same database structure, meaning changes to it must be coordinated. Read-only access for Retrieval must also be configured where supported by the selected database.
