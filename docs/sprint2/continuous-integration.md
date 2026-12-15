
# Continuous Integration

Related issue: #23.

## Pipeline

The GitHub Actions workflow is defined in
`.github/workflows/ci.yml` and runs automatically on
every push and pull request.

The pipeline currently consists of four main stages:

- Code quality checks using Ruff.
- Service-level automated tests using pytest.
- Integration tests using isolated Docker infrastructure.
- Docker build verification for all application services.

Linting, service-level tests and Docker builds run in
parallel. Integration tests run after all service-level
test jobs have passed.

## Code Quality

Ruff checks the Python code under `services`, `scripts`
and `tests`. Its configuration is defined in `ruff.toml`.

The selected rules focus on significant programming
errors rather than enforcing strict formatting conventions.

## Automated Tests and Coverage

Each service has an independent test job to avoid
dependency and module naming conflicts.

Coverage is measured using pytest-cov. The shared
configuration is defined in `.coveragerc`, which excludes
test files from the measurement.

Coverage results are displayed in the workflow logs and
uploaded as separate XML artifacts for each service.

Also, no minimum coverage threshold is currently enforced.

## Integration Testing

Integration tests use `docker-compose.test.yml` to start
isolated Qdrant and RabbitMQ instances.

The test infrastructure uses separate ports:

- Qdrant: 16333.
- RabbitMQ: 15673.

The infrastructure is removed after testing, even when
a test fails.

The current integration suite verifies:

- Document discovery using RabbitMQ.
- Retrieval using Qdrant.
- Hybrid search ranking.
- Indexing persistence and idempotency.
- HTTP communication between Chat and Retrieval.

The Chat integration test uses a real HTTP connection
while mocking the search internals and LLM response.

## Docker Build Verification

The workflow builds all application images defined in
Docker Compose using `.env.example`.

Real API credentials are not required for this stage.

Successful builds verify image construction, but do not
guarantee that all services operate correctly together.

## Local Verification

For local verification, run the following commands from the repository root,
with the required Python dependencies installed.

Linting:

    python -m ruff check services scripts tests

Integration testing:

    docker compose -p marp-integration -f docker-compose.test.yml up -d --wait
    python -m pytest tests/integration/ -v

Always remove the isolated test infrastructure afterwards:

    docker compose -p marp-integration -f docker-compose.test.yml down -v

Docker build verification:

    docker compose --env-file .env.example build

## Branch Protection

Branch protection rules enforce the following requirements
before merging changes into develop and main:

- Changes must be submitted through a pull request.
- At least one approval is required.
- All eight CI status checks must pass.
- Branches must be up to date before merging.
- Administrators cannot bypass these requirements.
- Force pushes and branch deletion are disabled.

These rules ensure that changes are reviewed and automatically
verified before integration.

## Limitations

The automated pipeline avoids external LLM requests
to reduce execution time and external dependencies.

Full system end-to-end testing and evaluation of
generated answers are performed separately.
