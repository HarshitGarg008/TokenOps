from app.core.security import (
    generate_api_key,
    hash_api_key,
)


def test_api_key_prefix():
    api_key = generate_api_key()

    assert api_key.startswith("tkops_")


def test_api_key_length():
    api_key = generate_api_key()

    assert len(api_key) == 49


def test_api_keys_are_unique():
    keys = {generate_api_key() for _ in range(100)}

    assert len(keys) == 100


def test_api_key_hash_length():
    api_key = generate_api_key()

    assert len(hash_api_key(api_key)) == 64


def test_api_key_hash_is_deterministic():
    api_key = generate_api_key()

    assert hash_api_key(api_key) == hash_api_key(api_key)


def test_different_keys_have_different_hashes():
    first_key = generate_api_key()
    second_key = generate_api_key()

    assert hash_api_key(first_key) != hash_api_key(second_key)


def test_hash_does_not_contain_raw_key():
    api_key = generate_api_key()

    assert api_key not in hash_api_key(api_key)
