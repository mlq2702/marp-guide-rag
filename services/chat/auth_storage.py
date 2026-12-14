import json
import os
import sqlite3
import time
from uuid import uuid4
from pathlib import Path
from contextlib import contextmanager


DB_PATH = Path(os.getenv(
    "AUTH_DB_PATH",
    str(Path(__file__).parent / "data" / "auth.db")
))


# open the database and close it when finished
@contextmanager
def connect_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        with connection:
            yield connection
    finally:
        connection.close()


# create the tables if they do not already exist
def init_db():
    with connect_db() as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY NOT NULL,
                user_id TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                FOREIGN KEY (user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_user_id
                ON sessions(user_id);
    CREATE TABLE IF NOT EXISTS conversations (
    conversation_id TEXT PRIMARY KEY NOT NULL,
    user_id TEXT NOT NULL,
    title TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS messages (
    message_id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    citations TEXT NOT NULL,
    created_at INTEGER NOT NULL,
    FOREIGN KEY (conversation_id)
        REFERENCES conversations(conversation_id)
        ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_conversations_user_id
    ON conversations(user_id);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_id
    ON messages(conversation_id);
        """)


# create a new user and prevent duplicate accounts
def create_user(email, password_hash):
    init_db()

    email = email.strip().lower()
    user_id = str(uuid4())

    with connect_db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO users
                (user_id, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(email) DO NOTHING
            """,
            (user_id, email, password_hash, int(time.time()))
        )

        if cursor.rowcount == 0:
            return None

    return user_id


# find a registered user by email
def get_user_by_email(email):
    init_db()

    email = email.strip().lower()

    with connect_db() as connection:
        return connection.execute(
            """
            SELECT user_id, email, password_hash
            FROM users
            WHERE email = ?
            """,
            (email,)
        ).fetchone()


SESSION_LIFETIME = 24 * 60 * 60


# create a session that expires after 24 hours
def create_session(user_id, token_hash):
    init_db()

    created_at = int(time.time())
    expires_at = created_at + SESSION_LIFETIME

    with connect_db() as connection:
        connection.execute(
            "DELETE FROM sessions WHERE expires_at <= ?",
            (created_at,)
        )

        connection.execute(
            """
            INSERT INTO sessions
                (token_hash, user_id, created_at, expires_at)
            VALUES (?, ?, ?, ?)
            """,
            (token_hash, user_id, created_at, expires_at)
        )

    return expires_at


# find the user connected to a valid session
def get_session_user(token_hash):
    init_db()

    with connect_db() as connection:
        return connection.execute(
            """
            SELECT users.user_id, users.email
            FROM sessions
            JOIN users ON sessions.user_id = users.user_id
            WHERE sessions.token_hash = ?
            AND sessions.expires_at > ?
            """,
            (token_hash, int(time.time()))
        ).fetchone()


# remove the session when the user logs out
def delete_session(token_hash):
    init_db()

    with connect_db() as connection:
        connection.execute(
            "DELETE FROM sessions WHERE token_hash = ?",
            (token_hash,)
        )

# create a conversation for a user
def create_conversation(user_id, title):
    init_db()

    conversation_id = str(uuid4())

    with connect_db() as connection:
        connection.execute(
            """
            INSERT INTO conversations
                (conversation_id, user_id, title, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (conversation_id, user_id, title, int(time.time()))
        )

    return conversation_id


# check if the conversation belongs to the user
def owns_conversation(user_id, conversation_id):
    init_db()

    with connect_db() as connection:
        conversation = connection.execute(
            """
            SELECT conversation_id
            FROM conversations
            WHERE conversation_id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        ).fetchone()

    return conversation is not None


# save a question and its answer
def save_message(user_id, conversation_id, question, answer, citations):
    init_db()

    with connect_db() as connection:
        cursor = connection.execute(
            """
            INSERT INTO messages
                (conversation_id, question, answer, citations, created_at)
            SELECT conversation_id, ?, ?, ?, ?
            FROM conversations
            WHERE conversation_id = ? AND user_id = ?
            """,
            (
                question,
                answer,
                json.dumps(citations),
                int(time.time()),
                conversation_id,
                user_id
            )
        )

        return cursor.rowcount == 1


# return only the user's conversations
def get_conversations(user_id):
    init_db()

    with connect_db() as connection:
        rows = connection.execute(
            """
            SELECT conversation_id, title, created_at
            FROM conversations
            WHERE user_id = ?
            ORDER BY created_at DESC, rowid DESC
            """,
            (user_id,)
        ).fetchall()

    return [dict(row) for row in rows]


# return a conversation and its messages
def get_conversation(user_id, conversation_id):
    init_db()

    with connect_db() as connection:
        conversation = connection.execute(
            """
            SELECT conversation_id, title, created_at
            FROM conversations
            WHERE conversation_id = ? AND user_id = ?
            """,
            (conversation_id, user_id)
        ).fetchone()

        if conversation is None:
            return None

        rows = connection.execute(
            """
            SELECT message_id, question, answer, citations, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY message_id
            """,
            (conversation_id,)
        ).fetchall()

    messages = []

    for row in rows:
        message = dict(row)
        message["citations"] = json.loads(message["citations"])
        messages.append(message)

    result = dict(conversation)
    result["messages"] = messages

    return result
