
import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError

password_hasher = PasswordHasher()


# hash the password before storing it
def hash_password(password):
    return password_hasher.hash(password)


# check if the password is correct
def verify_password(password, password_hash):
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


# generate a secure random session token
def generate_session_token():
    return secrets.token_urlsafe(32)


# hash the session token before storing it
def hash_session_token(token):
    return hashlib.sha256(token.encode()).hexdigest()
