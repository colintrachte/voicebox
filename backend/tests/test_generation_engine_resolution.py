"""Tests for generation request engine selection."""

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend import models
from backend.routes.generations import _resolve_generation_size


def _request(**kwargs) -> models.GenerationRequest:
    return models.GenerationRequest(profile_id="profile-1", text="hello", **kwargs)


def test_omitted_engine_does_not_override_profile_default():
    request = _request()

    assert request.engine is None


def test_explicit_engine_is_preserved():
    request = _request(engine="chatterbox")

    assert request.engine == "chatterbox"


def test_invalid_explicit_engine_is_rejected():
    with pytest.raises(ValidationError):
        _request(engine="invalid")


@pytest.mark.parametrize(
    ("engine", "size", "expected"),
    [
        ("qwen", None, "1.7B"),
        ("qwen", "0.6B", "0.6B"),
        ("qwen_custom_voice", "0.6B", "0.6B"),
        ("tada", None, "1B"),
        ("tada", _request().model_size, "1B"),
        ("tada", "3B", "3B"),
        ("kokoro", "1.7B", None),
    ],
)
def test_generation_size_matches_engine_registry(engine, size, expected):
    assert _resolve_generation_size(engine, size) == expected


def test_cross_engine_size_fails_before_queueing():
    with pytest.raises(HTTPException, match=r"0\.6B") as error:
        _resolve_generation_size("qwen", "3B")
    assert error.value.status_code == 400
