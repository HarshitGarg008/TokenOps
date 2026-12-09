from uuid import UUID

import pytest
import pytest_asyncio
from fastapi import HTTPException

from app.core.security import (
    decode_access_token,
    hash_refresh_token,
)
from app.repositories.session_repository import session_repository
from app.schemas.auth import RegisterRequest
from app.services.auth_service import auth_service
from app.services.session_service import session_service


@pytest_asyncio.fixture
async def registered_user(db):
    result = await auth_service.register(
        db,
        RegisterRequest(
            full_name="Test User",
            email="session@example.com",
            password="SecureTestPassword123",
            organization_name="Test Organization",
        ),
    )

    return result.user


@pytest.mark.asyncio
async def test_create_session(db, registered_user):
    tokens = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    payload = decode_access_token(tokens.access_token)

    assert payload["sub"] == str(registered_user.id)
    assert payload["sid"]
    assert tokens.refresh_token

    session = await session_repository.get_session(
        db,
        UUID(payload["sid"]),
    )

    assert session is not None
    assert session.user_id == registered_user.id
    assert session.revoked_at is None


@pytest.mark.asyncio
async def test_refresh_token_storage(db, registered_user):
    tokens = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    token_hash = hash_refresh_token(tokens.refresh_token)

    stored_token = await session_repository.get_refresh_token(
        db,
        token_hash,
    )

    assert stored_token is not None
    assert stored_token.token_hash == token_hash
    assert stored_token.token_hash != tokens.refresh_token
    assert stored_token.used_at is None


@pytest.mark.asyncio
async def test_refresh_rotation(db, registered_user):
    original = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    rotated = await session_service.refresh(
        db,
        original.refresh_token,
    )

    assert original.refresh_token != rotated.refresh_token
    assert original.access_token != rotated.access_token

    old_payload = decode_access_token(original.access_token)
    new_payload = decode_access_token(rotated.access_token)

    assert old_payload["sid"] == new_payload["sid"]

    old_token = await session_repository.get_refresh_token(
        db,
        hash_refresh_token(original.refresh_token),
    )

    assert old_token is not None
    assert old_token.used_at is not None


@pytest.mark.asyncio
async def test_refresh_reuse_detection(db, registered_user):
    original = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    rotated = await session_service.refresh(
        db,
        original.refresh_token,
    )

    with pytest.raises(HTTPException) as exc:
        await session_service.refresh(
            db,
            original.refresh_token,
        )

    assert exc.value.status_code == 401

    payload = decode_access_token(rotated.access_token)

    session = await session_repository.get_session(
        db,
        UUID(payload["sid"]),
    )

    assert session is not None
    assert session.revoked_at is not None

    with pytest.raises(HTTPException) as exc:
        await session_service.refresh(
            db,
            rotated.refresh_token,
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_logout(db, registered_user):
    tokens = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    payload = decode_access_token(tokens.access_token)

    await session_service.logout(
        db,
        UUID(payload["sid"]),
        registered_user.id,
    )

    with pytest.raises(HTTPException) as exc:
        await session_service.refresh(
            db,
            tokens.refresh_token,
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_multiple_sessions(db, registered_user):
    first = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    second = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    first_payload = decode_access_token(first.access_token)
    second_payload = decode_access_token(second.access_token)

    assert first_payload["sid"] != second_payload["sid"]

    await session_service.logout(
        db,
        UUID(first_payload["sid"]),
        registered_user.id,
    )

    with pytest.raises(HTTPException) as exc:
        await session_service.refresh(
            db,
            first.refresh_token,
        )

    assert exc.value.status_code == 401

    rotated = await session_service.refresh(
        db,
        second.refresh_token,
    )

    assert rotated.access_token


@pytest.mark.asyncio
async def test_logout_all(db, registered_user):
    first = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    second = await session_service.create_login_session(
        db,
        registered_user.id,
    )

    await session_service.logout_all(
        db,
        registered_user.id,
    )

    for tokens in [first, second]:
        with pytest.raises(HTTPException) as exc:
            await session_service.refresh(
                db,
                tokens.refresh_token,
            )

        assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_invalid_refresh_token(db):
    with pytest.raises(HTTPException) as exc:
        await session_service.refresh(
            db,
            "invalid-refresh-token",
        )

    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_get_user_sessions(db, registered_user):
    await session_service.create_login_session(
        db,
        registered_user.id,
        user_agent="Chrome",
    )

    await session_service.create_login_session(
        db,
        registered_user.id,
        user_agent="Safari",
    )

    sessions = await session_service.get_sessions(
        db,
        registered_user.id,
    )

    assert len(sessions) == 2

    user_agents = {session.user_agent for session in sessions}

    assert user_agents == {"Chrome", "Safari"}
