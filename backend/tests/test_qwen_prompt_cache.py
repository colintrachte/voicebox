"""Exercise Qwen prompt identity and real weights-only persistence without model weights."""

import hashlib
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import torch

from backend.backends.pytorch_backend import PyTorchTTSBackend
from backend.utils import cache


@pytest.fixture
def backend(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "_get_cache_dir", lambda: tmp_path)
    monkeypatch.setattr(cache, "_memory_cache", {})
    monkeypatch.setattr(PyTorchTTSBackend, "_get_device", lambda _: "cpu")
    monkeypatch.setitem(sys.modules, "qwen_tts", SimpleNamespace(VoiceClonePromptItem=SimpleNamespace))

    def encode(*, ref_audio, ref_text, x_vector_only_mode):
        return [
            SimpleNamespace(
                ref_code=torch.arange(12).reshape(3, 4),
                ref_spk_embedding=torch.ones(5),
                ref_text=ref_text,
                x_vector_only_mode=x_vector_only_mode,
                icl_mode=not x_vector_only_mode,
            )
        ]

    backend = PyTorchTTSBackend()
    backend._current_model_size = backend.model_size
    backend.model = Mock()
    backend.model.create_voice_clone_prompt.side_effect = encode
    return backend


async def test_prompt_preserves_transcript_across_memory_and_disk_hits(backend, tmp_path):
    audio = tmp_path / "ref.wav"
    audio.write_bytes(b"reference")
    text = " Exact transcript!"
    digest = cache.get_cache_key(audio, text)
    assert digest == hashlib.md5(audio.read_bytes() + text.encode()).hexdigest()
    cache.cache_voice_prompt(digest, {"ref_audio": str(audio), "ref_text": text})

    original, hit = await backend.create_voice_prompt(str(audio), text)
    assert not hit
    for disk in (False, True):
        if disk:
            cache.clear_voice_prompt_memory_cache()
        result, hit = await backend.create_voice_prompt(str(audio), text)
        assert hit
        (item,) = result
        assert item.ref_text == text
        assert item.icl_mode
        assert not item.x_vector_only_mode
        assert torch.equal(item.ref_code, original[0].ref_code)
        assert torch.equal(item.ref_spk_embedding, original[0].ref_spk_embedding)
    backend.model.create_voice_clone_prompt.assert_called_once()

    assert not (await backend.create_voice_prompt(str(audio), text, use_cache=False))[1]
    assert not (await backend.create_voice_prompt(str(audio), text.strip()))[1]
    backend.model_size = backend._current_model_size = "0.6B"
    assert not (await backend.create_voice_prompt(str(audio), text))[1]
    audio.write_bytes(b"other reference")
    assert not (await backend.create_voice_prompt(str(audio), text))[1]
    assert backend.model.create_voice_clone_prompt.call_count == 5


def test_interrupted_write_preserves_previous_disk_prompt(backend, tmp_path, monkeypatch):
    cache.cache_voice_prompt("key", {"code": torch.ones(1)})

    def interrupted_save(_prompt, stream):
        stream.write(b"incomplete")
        raise OSError("disk full")

    monkeypatch.setattr(torch, "save", interrupted_save)
    cache.cache_voice_prompt("key", {"code": torch.zeros(1)})
    cache.clear_voice_prompt_memory_cache()
    assert cache.get_cached_voice_prompt("key")["code"].item() == 1
    assert list(tmp_path.iterdir()) == [tmp_path / "key.prompt"]
