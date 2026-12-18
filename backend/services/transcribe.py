"""
STT (Speech-to-Text) module - delegates to backend abstraction layer.
"""

from sqlalchemy.orm import Session

from ..backends import WHISPER_HF_REPOS, STTBackend, get_stt_backend
from . import settings


def resolve_stt_model(requested: str | None, db: Session) -> str:
    """Use the Capture preference unless overridden, independent of the last loaded model."""
    size = requested or settings.get_capture_settings(db).stt_model
    if size not in WHISPER_HF_REPOS:
        raise ValueError(f"Invalid model size '{size}'. Must be one of: {', '.join(WHISPER_HF_REPOS)}")
    return size


def get_whisper_model() -> STTBackend:
    """
    Get STT backend instance (MLX or PyTorch based on platform).

    Returns:
        STT backend instance
    """
    return get_stt_backend()


def unload_whisper_model():
    """Unload Whisper model to free memory."""
    backend = get_stt_backend()
    backend.unload_model()
