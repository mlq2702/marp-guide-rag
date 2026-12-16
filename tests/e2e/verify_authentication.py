import requests
import uuid
import secrets

BASE = "http://127.0.0.1:8002"


def check(label, response, expected):
    print(f"{label}: HTTP {response.status_code}")
    assert response.status_code == expected, label
    return response


a = requests.Session()
b = requests.Session()

credentials_a = {
    "email": f"e2e-a-{uuid.uuid4().hex[:8]}@example.com",
    "password": secrets.token_urlsafe(24)
}

credentials_b = {
    "email": f"e2e-b-{uuid.uuid4().hex[:8]}@example.com",
    "password": secrets.token_urlsafe(24)
}

# Unauthenticated access
check(
    "Unauthenticated chat",
    requests.post(
        BASE + "/chat",
        json={"message": "Test"},
        timeout=30
    ),
    401
)

# Account registration
for label, credentials in [
    ("User A", credentials_a),
    ("User B", credentials_b)
]:
    check(
        label + " registration",
        requests.post(
            BASE + "/auth/register",
            json=credentials,
            timeout=30
        ),
        201
    )

# Authentication
for label, session, credentials in [
    ("User A", a, credentials_a),
    ("User B", b, credentials_b)
]:
    check(
        label + " login",
        session.post(
            BASE + "/auth/login",
            json=credentials,
            timeout=30
        ),
        200
    )

    identity = check(
        label + " identity",
        session.get(BASE + "/auth/me", timeout=30),
        200
    ).json()

    assert identity["email"] == credentials["email"]

# Real authenticated RAG request
response = check(
    "Authenticated Chat request",
    a.post(
        BASE + "/chat",
        json={
            "message": "How do students apply for full-time and part-time undergraduate programmes?"
        },
        timeout=150
    ),
    200
).json()

conversation_id = response["conversation_id"]

print("\nAnswer:", response["answer"])
print("Citations:", response["citations"])

# Conversation ownership
check(
    "Owner accesses conversation",
    a.get(
        BASE + "/conversations/" + conversation_id,
        timeout=30
    ),
    200
)

check(
    "Other user accesses conversation",
    b.get(
        BASE + "/conversations/" + conversation_id,
        timeout=30
    ),
    404
)

check(
    "Other user writes to conversation",
    b.post(
        BASE + "/chat",
        json={
            "message": "Unauthorised message",
            "conversation_id": conversation_id
        },
        timeout=30
    ),
    404
)

conversations = check(
    "User B conversation list",
    b.get(BASE + "/conversations", timeout=30),
    200
).json()

assert all(
    c["conversation_id"] != conversation_id
    for c in conversations["conversations"]
)

# Logout and server-side invalidation
old_token = a.cookies.get("marp_session")
assert old_token

check(
    "User A logout",
    a.post(BASE + "/auth/logout", timeout=30),
    200
)

check(
    "Logged-out session",
    a.get(BASE + "/auth/me", timeout=30),
    401
)

check(
    "Reuse invalidated session token",
    requests.get(
        BASE + "/auth/me",
        cookies={"marp_session": old_token},
        timeout=30
    ),
    401
)

check(
    "User B logout",
    b.post(BASE + "/auth/logout", timeout=30),
    200
)

print("\nALL AUTHENTICATION AND ISOLATION CHECKS PASSED")