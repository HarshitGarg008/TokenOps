import pytest

from app.core.config import settings
from app.gateway.router import model_router
from app.schemas.gateway import ChatRequest


@pytest.fixture(autouse=True)
def configure_routing(monkeypatch):

    monkeypatch.setattr(
        settings,
        "AUTO_ROUTING_ENABLED",
        True,
    )

    monkeypatch.setattr(
        settings,
        "ROUTING_COMPLEX_INPUT_CHARS",
        2000,
    )

    monkeypatch.setattr(
        settings,
        "ROUTING_LONG_INPUT_CHARS",
        12000,
    )

    monkeypatch.setattr(
        settings,
        "ROUTING_COMPLEX_OUTPUT_TOKENS",
        2048,
    )


def make_request(
    prompt="What is Redis?",
    model="auto",
    max_tokens=512,
):

    return ChatRequest(
        model=model,
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        temperature=0,
        max_tokens=max_tokens,
    )


def test_simple_request():

    decision = model_router.route(make_request())

    assert decision.selected_model == "fast-model"
    assert decision.reason == "simple_request"


def test_complex_request():

    decision = model_router.route(make_request(prompt="Design a distributed system"))

    assert decision.selected_model == "smart-model"


def test_long_context_request():

    decision = model_router.route(make_request(prompt="a" * 12000))

    assert decision.selected_model == "gemini-model"
    assert decision.reason == "long_context_request"


def test_complex_input_length():

    decision = model_router.route(make_request(prompt="a" * 2000))

    assert decision.selected_model == "smart-model"
    assert decision.reason == "complex_input_length"


def test_large_output_requirement():

    decision = model_router.route(make_request(max_tokens=2048))

    assert decision.selected_model == "smart-model"
    assert decision.reason == "large_output_requirement"


@pytest.mark.parametrize(
    "model",
    [
        "fast-model",
        "smart-model",
        "gemini-model",
    ],
)
def test_explicit_model_preserved(model):

    decision = model_router.route(
        make_request(
            model=model,
            prompt="Design a distributed system",
        )
    )

    assert decision.selected_model == model
    assert decision.reason == "explicit_model_selection"


def test_disabled_auto_routing(monkeypatch):

    monkeypatch.setattr(
        settings,
        "AUTO_ROUTING_ENABLED",
        False,
    )

    decision = model_router.route(make_request(prompt="Design a distributed system"))

    assert decision.selected_model == "fast-model"
    assert decision.reason == "auto_routing_disabled"


def test_original_request_not_modified():

    request = make_request(prompt="Design a distributed system")

    model_router.route(request)

    assert request.model == "auto"


def test_case_insensitive_keywords():

    decision = model_router.route(make_request(prompt="Explain SYSTEM DESIGN"))

    assert decision.selected_model == "smart-model"


def test_long_context_has_priority():

    decision = model_router.route(make_request(prompt="Design a system " + "a" * 12000))

    assert decision.selected_model == "gemini-model"


def test_keyword_word_boundaries():

    decision = model_router.route(make_request(prompt="What is a debugger?"))

    assert decision.selected_model == "fast-model"
