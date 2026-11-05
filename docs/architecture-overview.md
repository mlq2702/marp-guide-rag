# MARP-Guide Architecture Overview
```mermaid
flowchart LR
    ING["Ingestion"]
    EXT["Extraction"]
    IDX["Indexing"]
    RET["Retrieval"]
    CHAT["Chat"]

    MQ["RabbitMQ"]
    SQLITE[("SQLite")]
    VDB[("Vector Database")]
    LLM["OpenRouter"]

    ING -.-> MQ
    MQ -.-> EXT
    EXT -.-> MQ
    MQ -.-> IDX
    IDX -.-> MQ

    IDX -->|REST| EXT
    EXT --> SQLITE
    IDX --> VDB

    CHAT -->|REST| RET
    RET --> VDB
    CHAT -->|REST| LLM
```
