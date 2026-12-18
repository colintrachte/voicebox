"""
Voice prompt caching utilities.
"""

import hashlib
import logging
import tempfile
from pathlib import Path
from typing import Any

import torch

from .. import config

logger = logging.getLogger(__name__)


def _get_cache_dir() -> Path:
    """Get cache directory from config."""
    return config.get_cache_dir()


# In-memory cache - can store dict (voice prompt) or tensor (legacy)
_memory_cache: dict[str, torch.Tensor | dict[str, Any]] = {}


def get_cache_key(audio_path: str, reference_text: str) -> str:
    """
    Generate cache key from audio file and reference text.

    Args:
        audio_path: Path to audio file
        reference_text: Reference text

    Returns:
        Cache key (MD5 hash)
    """
    # Hash audio and transcript in the original order without materializing a
    # second full recording for the concatenated bytes.
    with open(audio_path, "rb") as f:
        digest = hashlib.file_digest(f, "md5")
    digest.update(reference_text.encode("utf-8"))
    return digest.hexdigest()


def get_cached_voice_prompt(
    cache_key: str,
) -> torch.Tensor | dict[str, Any] | None:
    """
    Get cached voice prompt if available.

    Args:
        cache_key: Cache key

    Returns:
        Cached voice prompt (dict or tensor) or None
    """
    # Check in-memory cache
    cached = _memory_cache.get(cache_key)
    if cached is not None:
        return cached

    # Check disk cache
    cache_file = _get_cache_dir() / f"{cache_key}.prompt"
    if cache_file.exists():
        try:
            prompt = torch.load(cache_file, weights_only=True)
            _memory_cache[cache_key] = prompt
            return prompt
        except Exception as exc:
            # A failed read can also be a transient sharing conflict. Leave
            # replacement of corrupt files to the next successful encoding.
            logger.debug("Cannot read voice prompt %s: %s", cache_key, exc)

    return None


def cache_voice_prompt(
    cache_key: str,
    voice_prompt: torch.Tensor | dict[str, Any],
) -> None:
    """
    Cache voice prompt to memory and disk.

    Args:
        cache_key: Cache key
        voice_prompt: Voice prompt (dict or tensor)
    """
    # Store in memory
    _memory_cache[cache_key] = voice_prompt

    # torch.save handles dicts and tensors. Publish only a complete file so
    # concurrent readers cannot mistake an in-progress write for corruption.
    temp_path = None
    try:
        cache_file = _get_cache_dir() / f"{cache_key}.prompt"
        with tempfile.NamedTemporaryFile(dir=cache_file.parent, delete=False) as tmp:
            temp_path = Path(tmp.name)
            torch.save(voice_prompt, tmp)
        temp_path.replace(cache_file)
    except (OSError, RuntimeError) as exc:
        logger.warning("Could not persist voice prompt %s: %s", cache_key, exc)
    finally:
        if temp_path:
            temp_path.unlink(missing_ok=True)


def clear_voice_prompt_memory_cache() -> None:
    """
    Drop the in-memory voice prompt cache without touching the disk cache.

    Backends call this when a TTS model unloads: the cached prompts (tensors
    or device-backed dicts produced by that model) would otherwise keep
    referencing memory forever, since nothing else ever clears this
    process-lifetime dict. The disk cache is left alone, so the next
    generation just reloads the prompt from disk instead of recomputing it.
    """
    _memory_cache.clear()


def clear_voice_prompt_cache() -> int:
    """
    Clear all voice prompt caches (memory and disk).

    Returns:
        Number of cache files deleted
    """
    # Clear memory cache
    _memory_cache.clear()

    # Clear disk cache
    cache_dir = _get_cache_dir()
    deleted_count = 0

    if cache_dir.exists():
        # Delete prompt cache files
        for cache_file in cache_dir.glob("*.prompt"):
            try:
                cache_file.unlink()
                deleted_count += 1
            except Exception as e:
                logger.warning("Failed to delete cache file %s: %s", cache_file, e)

        # Delete combined audio files
        for audio_file in cache_dir.glob("combined_*.wav"):
            try:
                audio_file.unlink()
                deleted_count += 1
            except Exception as e:
                logger.warning("Failed to delete combined audio file %s: %s", audio_file, e)

    return deleted_count


def clear_profile_cache(profile_id: str) -> int:
    """
    Clear cache files for a specific profile.

    Args:
        profile_id: Profile ID

    Returns:
        Number of cache files deleted
    """
    cache_dir = _get_cache_dir()
    deleted_count = 0

    if cache_dir.exists():
        # Delete combined audio files for this profile
        pattern = f"combined_{profile_id}_*.wav"
        for audio_file in cache_dir.glob(pattern):
            try:
                audio_file.unlink()
                deleted_count += 1
            except Exception as e:
                logger.warning("Failed to delete combined audio file %s: %s", audio_file, e)

    return deleted_count
