"""Text and sample integrity across long-form generation boundaries."""

import numpy as np
import pytest

from backend.utils.chunked_tts import concatenate_audio_chunks, generate_chunked, split_text_into_chunks


@pytest.mark.parametrize(
    ("line", "limit", "expected"),
    [
        ("I paid $1,234.50 today.", 10, ["I paid", "$1,234.50", "today."]),
        ("Meet at 12:30 tomorrow", 11, ["Meet at", "12:30", "tomorrow"]),
        ("Hello [very loud laugh] world.", 17, ["Hello", "[very loud laugh]", "world."]),
        ("Before [a! b] after", 11, ["Before", "[a! b]", "after"]),
        ("Before [a。 b] after", 11, ["Before", "[a。 b]", "after"]),
        ("I live in the U.S. near home.", 23, ["I live in the U.S. near", "home."]),
        ("Hello. Test 2. Next sentence!", 16, ["Hello. Test 2.", "Next sentence!"]),
        ("abc\ndefgh ijk", 7, ["abc", "defgh", "ijk"]),
        ("Hi [laugh]again", 10, ["Hi [laugh]", "again"]),
        ("abcdefghi", 4, ["abcd", "efgh", "i"]),
    ],
)
def test_split_boundaries(line, limit, expected):
    assert split_text_into_chunks(line, limit) == expected


def test_oversized_or_unclosed_brackets_cannot_stall_or_drop_text():
    with pytest.raises(ValueError, match="positive"):
        split_text_into_chunks("word", 0)
    for line in ("[many words in a long tag]", "[unfinished words", "x[breath]y"):
        parts = split_text_into_chunks(line, 4)
        assert "".join(parts).replace(" ", "") == line.replace(" ", "")
        assert all(0 < len(part) <= 4 for part in parts)


@pytest.mark.parametrize("fade", [0, 1, 3, 50])
def test_crossfade_matches_incremental_mix_without_mutating_inputs(fade):
    rng = np.random.default_rng(42)
    chunks = [rng.standard_normal(n, dtype=np.float32) for n in (0, 3, 1, 0, 10, 2, 87, 55)]
    for chunk in chunks:
        chunk.flags.writeable = False
    expected = chunks[0].copy()
    for chunk in chunks[1:]:
        n = min(fade, len(expected), len(chunk))
        if n:
            expected[-n:] = expected[-n:] * np.linspace(1, 0, n, dtype=np.float32) + chunk[:n] * np.linspace(
                0, 1, n, dtype=np.float32
            )
        expected = np.concatenate((expected, chunk[n:]))
    actual = concatenate_audio_chunks(chunks, 1000, fade)
    np.testing.assert_array_equal(actual, expected, strict=True)


@pytest.mark.asyncio
async def test_generate_keeps_direction_seed_and_last_word():
    calls = []

    class Backend:
        async def generate(self, text, prompt, language, seed, instruct):
            calls.append((text, language, seed, instruct))
            return np.ones(10, dtype=np.float32), 1000

    audio, sr = await generate_chunked(
        Backend(), "First. Second. Last.", {}, seed=0, instruct="calm", max_chunk_chars=8, crossfade_ms=2
    )
    assert (len(audio), sr) == (26, 1000)
    assert calls == [("First.", "en", 0, "calm"), ("Second.", "en", 1, "calm"), ("Last.", "en", 2, "calm")]


@pytest.mark.parametrize(("length", "rate", "message"), [(0, 24000, "empty audio"), (4, 16000, "chunk 2")])
async def test_generation_rejects_missing_audio_or_inconsistent_sample_rate(length, rate, message):
    class Backend:
        async def generate(self, text, *_args):
            if text == "First.":
                return np.ones(4), 24000
            return np.ones(length), rate

    with pytest.raises(RuntimeError, match=message):
        await generate_chunked(Backend(), "First. Last.", {}, max_chunk_chars=7)
