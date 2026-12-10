from uuid import uuid4

from app.core.config import settings
from app.gateway.cache import gateway_cache
from app.schemas.gateway import ChatRequest, Message


def make_request(
    prompt="Explain Redis",
    model="fast-model",
    temperature=0,
):
    return ChatRequest(
        model=model,
        messages=[
            Message(
                role="user",
                content=prompt,
            )
        ],
        temperature=temperature,
    )


def test_identical_requests_generate_same_key():
    organization_id = uuid4()

    key1 = gateway_cache.generate_key(
        make_request(),
        organization_id,
    )

    key2 = gateway_cache.generate_key(
        make_request(),
        organization_id,
    )

    assert key1 == key2


def test_different_prompts_generate_different_keys():
    organization_id = uuid4()

    key1 = gateway_cache.generate_key(
        make_request("Explain Redis"),
        organization_id,
    )

    key2 = gateway_cache.generate_key(
        make_request("Explain Kafka"),
        organization_id,
    )

    assert key1 != key2


def test_organization_isolation():
    request = make_request()

    key1 = gateway_cache.generate_key(
        request,
        uuid4(),
    )

    key2 = gateway_cache.generate_key(
        request,
        uuid4(),
    )

    assert key1 != key2


def test_team_isolation():
    request = make_request()
    organization_id = uuid4()

    key1 = gateway_cache.generate_key(
        request,
        organization_id,
        uuid4(),
    )

    key2 = gateway_cache.generate_key(
        request,
        organization_id,
        uuid4(),
    )

    assert key1 != key2


def test_different_models_generate_different_keys():
    organization_id = uuid4()

    key1 = gateway_cache.generate_key(
        make_request(model="fast-model"),
        organization_id,
    )

    key2 = gateway_cache.generate_key(
        make_request(model="smart-model"),
        organization_id,
    )

    assert key1 != key2


def test_temperature_zero_is_cacheable(monkeypatch):
    monkeypatch.setattr(settings, "CACHE_ENABLED", True)

    assert gateway_cache.is_cacheable(make_request(temperature=0))


def test_nonzero_temperature_bypasses_cache():
    assert not gateway_cache.is_cacheable(make_request(temperature=0.7))


def test_disabled_cache(monkeypatch):
    monkeypatch.setattr(settings, "CACHE_ENABLED", False)

    assert not gateway_cache.is_cacheable(make_request())


def test_different_max_tokens_generate_different_keys():
    organization_id = uuid4()

    request1 = make_request()

    request2 = request1.model_copy(update={"max_tokens": 1024})

    assert gateway_cache.generate_key(
        request1,
        organization_id,
    ) != gateway_cache.generate_key(
        request2,
        organization_id,
    )
