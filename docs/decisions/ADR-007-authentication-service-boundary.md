STATUS: Proposed

CONTEXT:
ADR-001 originally planned Authentication as an independent
microservice for Sprint 2.

During implementation, authentication and session management
were integrated into the existing Chat service.

Currently, Chat is the only service that requires user identity,
session validation and conversation ownership checks.

ALTERNATIVES CONSIDERED:

1. Introduce a dedicated Authentication microservice.
2. Integrate Authentication into the existing Chat service
   while separating its internal responsibilities.

DECISION:
Authentication is implemented within the Chat service.

Its responsibilities are separated into dedicated modules:

- auth_routes.py: Authentication endpoints.
- auth_security.py: Password hashing and session token security.
- auth_storage.py: Account, session and conversation storage.

SQLite provides persistent storage through a dedicated
Docker volume.

This decision supersedes the Authentication service boundary
originally described in ADR-001.

RATIONALE:
Keeping Authentication within Chat avoids introducing an additional network dependency for session validation and simplifies conversation ownership checks.

Since the system handles sensitive information such as email addresses, passwords and session tokens, integrating Authentication within Chat also reduces the need to exchange authentication-related information between microservices.

Password hashing, session validation and access control are performed locally within the same service boundary.

Although a dedicated Authentication microservice would provide better separation of responsibilities and independent scalability, the current approach reduces communication overhead, deployment complexity and the number of internal interfaces that need to be secured.

Given the current system scope, where Chat is the only service requiring user authentication, the integrated approach represents a reasonable trade-off.

Given the current system scope, a separate Authentication
deployment would introduce additional communication and
deployment complexity.

CONSEQUENCES:
Authentication and Chat cannot be deployed or scaled
independently.

Although their responsibilities are separated at module level,
both components share the same service boundary.

A dedicated Authentication service could be introduced if
other services require user identity verification or
independent authentication scaling in the future.

VERIFICATION:
The implementation was integrated through PR #57.

Authentication, conversation isolation and server-side
session invalidation were successfully verified against
the deployed backend.

See ../sprint2/end-to-end-testing.md for verification results.
