
import os
import re

from fastapi import APIRouter, HTTPException, Request, Response, Depends
from pydantic import BaseModel

import auth_storage
import auth_security


router = APIRouter(prefix="/auth")

COOKIE_NAME = "marp_session"

# used when the email does not exist
DUMMY_PASSWORD_HASH = auth_security.hash_password(
    auth_security.generate_session_token()
)


class Credentials(BaseModel):
    email: str
    password: str


# return the trusted frontend addresses
def get_allowed_origins():
    origins = os.getenv(
        "AUTH_ALLOWED_ORIGINS",
        "http://localhost:3000,http://localhost:5173,"
        "http://127.0.0.1:3000,http://127.0.0.1:5173,"
        "http://localhost:8002,http://127.0.0.1:8002"
    )

    return [
        origin.strip()
        for origin in origins.split(",")
        if origin.strip()
    ]


# reject requests from untrusted websites
def check_origin(request: Request):
    origin = request.headers.get("origin")

    if origin and origin not in get_allowed_origins():
        raise HTTPException(
            status_code=403,
            detail="Untrusted origin"
        )


# identify the user from the session cookie
def get_current_user(request: Request):
    token = request.cookies.get(COOKIE_NAME)

    if token:
        token_hash = auth_security.hash_session_token(token)
        user = auth_storage.get_session_user(token_hash)

        if user:
            return dict(user)

    raise HTTPException(
        status_code=401,
        detail="Authentication required"
    )


# register a new account
@router.post("/register", status_code=201)
def register(credentials: Credentials, request: Request):
    check_origin(request)

    email = credentials.email.strip().lower()
    password = credentials.password

    if len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", email
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    if not 12 <= len(password) <= 128:
        raise HTTPException(
            status_code=400,
            detail="Password must contain 12 to 128 characters"
        )

    password_hash = auth_security.hash_password(password)

    user_id = auth_storage.create_user(email, password_hash)

    if user_id is None:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    return {"user_id": user_id, "email": email}


# log in and create a session cookie
@router.post("/login")
def login(
    credentials: Credentials,
    request: Request,
    response: Response
):
    check_origin(request)

    if len(credentials.email) > 254 or len(credentials.password) > 128:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    user = auth_storage.get_user_by_email(credentials.email)

    password_hash = (
        user["password_hash"] if user else DUMMY_PASSWORD_HASH
    )

    valid_password = auth_security.verify_password(
        credentials.password, password_hash
    )

    if not user or not valid_password:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    old_token = request.cookies.get(COOKIE_NAME)

    if old_token:
        auth_storage.delete_session(
            auth_security.hash_session_token(old_token)
        )

    token = auth_security.generate_session_token()
    token_hash = auth_security.hash_session_token(token)

    auth_storage.create_session(user["user_id"], token_hash)

    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true",
        samesite="lax",
        max_age=auth_storage.SESSION_LIFETIME,
        path="/"
    )

    return {
        "user_id": user["user_id"],
        "email": user["email"]
    }


# log out and invalidate the session
@router.post("/logout")
def logout(request: Request, response: Response):
    check_origin(request)

    token = request.cookies.get(COOKIE_NAME)

    if token:
        auth_storage.delete_session(
            auth_security.hash_session_token(token)
        )

    response.delete_cookie(
        COOKIE_NAME,
        path="/",
        httponly=True,
        secure=os.getenv("AUTH_COOKIE_SECURE", "false").lower() == "true",
        samesite="lax"
    )

    return {"status": "logged out"}


# return the currently authenticated user
@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return user
