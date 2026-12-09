import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_password_hashing():
    password = "TokenOps@Secure123"

    hashed = hash_password(password)

    assert hashed != password
    assert hashed.startswith("$argon2id$")
    assert verify_password(password, hashed)


def test_incorrect_password():
    hashed = hash_password("CorrectPassword123")

    assert not verify_password(
        "WrongPassword123",
        hashed,
    )


def test_password_salt():
    password = "TokenOps@Secure123"

    assert hash_password(password) != hash_password(password)


def test_create_access_token():
    user_id = uuid.uuid4()
    session_id = uuid.uuid4()

    token = create_access_token(
        user_id=user_id,
        session_id=session_id,
    )

    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["sid"] == str(session_id)
    assert payload["type"] == "access"
    assert "exp" in payload
    assert "jti" in payload


def test_invalid_token():
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("invalid-token")


def test_expired_token():
    now = datetime.now(UTC)

    payload = {
        "sub": str(uuid.uuid4()),
        "sid": str(uuid.uuid4()),
        "type": "access",
        "iat": now - timedelta(hours=2),
        "exp": now - timedelta(hours=1),
        "jti": str(uuid.uuid4()),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_refresh_token_generation():
    token1 = generate_refresh_token()
    token2 = generate_refresh_token()

    assert token1 != token2
    assert len(token1) >= 64


def test_refresh_token_hashing():
    token = generate_refresh_token()

    hashed = hash_refresh_token(token)

    assert hashed != token
    assert len(hashed) == 64
    assert hashed == hash_refresh_token(token)


def test_missing_session_claim():
    now = datetime.now(UTC)

    payload = {
        "sub": str(uuid.uuid4()),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "jti": str(uuid.uuid4()),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(jwt.MissingRequiredClaimError) as exc:
        decode_access_token(token)

    assert exc.value.claim == "sid"


def test_invalid_token_type():
    now = datetime.now(UTC)

    payload = {
        "sub": str(uuid.uuid4()),
        "sid": str(uuid.uuid4()),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(minutes=30),
        "jti": str(uuid.uuid4()),
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
    }

    token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(
        jwt.InvalidTokenError,
        match="Invalid token type",
    ):
        decode_access_token(token)
