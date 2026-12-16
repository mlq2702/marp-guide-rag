# End-to-End Verification Scripts

These scripts verify interactions between real deployed
services rather than isolated components or mocked
dependencies.

They are executed manually and separately from the
automated CI pipeline because they require a running
system, persistent storage and, in some cases, external
LLM requests.

## Prerequisites

- Docker and Docker Compose.
- Python with requests installed.
- Valid environment configuration.
- Available OpenRouter API credentials.

Stop the regular environment before starting the isolated
environment, as both use the same host ports.

    docker compose stop
    docker compose -p marp-e2e up -d --build --wait --wait-timeout 300

Trigger document discovery:

    curl.exe -X POST http://127.0.0.1:8004/documents/discover

Wait until document processing has completed before
executing the verification scripts.

## Verification Scripts

### Authentication and Session Isolation

    python tests/e2e/verify_authentication.py

Verifies account registration, authentication, protected
endpoints, conversation ownership, cross-user access
restrictions and server-side session invalidation.

This script creates two temporary test accounts and
performs one authenticated RAG request using OpenRouter.

### Document Completeness

    python tests/e2e/verify_document_completeness.py

Compares discovered document identifiers with the
identifiers stored in Qdrant.

Run this after successful document processing and before
introducing the synthetic extraction failure.

### Extraction Failure Propagation

From PowerShell:

    Get-Content tests/e2e/verify_extraction_failure.py -Raw |
        docker compose -p marp-e2e exec -T ingestion python -

The script runs inside the Ingestion container because
it uses the existing storage and publishing modules.

It introduces a synthetic document with an unavailable
PDF URL and verifies that the document status eventually
becomes extraction_failed.

Verify afterwards that the number of indexed chunks
has not changed.

## Recorded Results

The results directory contains outputs from the original
manual executions of these scripts.

Authentication was verified against develop commit
6beb5f9 before the Frontend integration.

Document completeness and extraction failure propagation
were verified against develop commit e003a16 using a
fresh isolated deployment.

The scripts were subsequently preserved in the repository
to support reproducibility.

## Cleanup

After completing all verification scenarios, remove only
the isolated test environment:

    docker compose -p marp-e2e down -v

Restore the normal environment:

    docker compose up -d --build

## Further Documentation

See [End-to-End Testing](../../docs/sprint2/end-to-end-testing.md)
for the complete methodology, manual Frontend checks,
expected results, actual results and known limitations.
