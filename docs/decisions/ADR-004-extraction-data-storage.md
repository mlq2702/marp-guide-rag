STATUS: Accepted

CONTEXT: Select a storage solution for Extraction to persist extracted PDF content, metadata and document versions.

ALTERNATIVES CONSIDERED:
We considered SQLite, PostgreSQL and file-based storage using JSON files.

DECISION:
We selected SQLite as Extraction's internal database to store document versions, extracted page-level text and metadata.

Only Extraction will access this database directly. Other services will retrieve its data through Extraction's REST API.

RATIONALE:
SQLite is lightweight, requires no separate database server and is sufficient for the relatively small number of MARP documents we expect to process.

PostgreSQL offers better support for concurrent access and larger workloads, but adds unnecessary deployment complexity. JSON files would be simple, but make structured queries and version management less convenient.

CONSEQUENCES:
SQLite simplifies development and deployment, but is less suitable for heavy concurrent writes or significant growth. The database file must be stored persistently to prevent data loss when the service is redeployed.
