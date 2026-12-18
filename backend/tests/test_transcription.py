"""Profile upload and transcription with an isolated DB and no model downloads."""

import asyncio
import io
import tempfile
from unittest.mock import AsyncMock, Mock

import numpy as np
import pytest
import soundfile as sf
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.database import Base, CaptureSettings, get_db
from backend.mcp_server import tools
from backend.routes import profiles, transcription
from backend.utils.tasks import TaskManager


@pytest.fixture
async def client(tmp_path, monkeypatch):
    app = FastAPI()
    app.include_router(transcription.router)
    app.include_router(profiles.router)
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add(CaptureSettings(id=1, stt_model="small"))
        db.commit()

        def isolated_session():
            yield db

        app.dependency_overrides[get_db] = isolated_session
        monkeypatch.setattr(tools, "get_db", isolated_session)
        monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
            yield http
    engine.dispose()


@pytest.fixture
def whisper(monkeypatch):
    backend = Mock(model_size="base", transcribe=AsyncMock(return_value="draft"))
    backend.is_loaded.return_value = True
    backend._is_model_cached.return_value = True
    monkeypatch.setattr(transcription.transcribe, "get_whisper_model", lambda: backend)
    return backend


def _recording(fmt="WAV"):
    data = io.BytesIO()
    sf.write(data, np.zeros(2400), 24000, format=fmt)
    return {"file": (f"test.{fmt.lower()}", data.getvalue())}


@pytest.mark.parametrize(("model", "expected"), [(None, "small"), ("medium", "medium"), ("base", "base")])
async def test_uses_saved_model_unless_overridden(client, whisper, model, expected, tmp_path):
    data = {"language": "en"}
    if model:
        data["model"] = model
    response = await client.post("/transcribe", data=data, files=_recording("FLAC"))
    assert response.status_code == 200
    assert response.json() == {"text": "draft", "duration": 0.1}
    path, language, size = whisper.transcribe.await_args.args
    assert (language, size) == ("en", expected)
    assert path.endswith(".stt.wav")
    assert not list(tmp_path.iterdir())


async def test_invalid_override_rejected_before_decode(client, whisper):
    response = await client.post("/transcribe", data={"model": "unknown"}, files={"file": ("a.wav", b"bad")})
    assert response.status_code == 400
    assert "Invalid model size" in response.json()["detail"]
    whisper.transcribe.assert_not_called()


@pytest.mark.usefixtures("client")
async def test_mcp_uses_same_preference_but_never_triggers_download(tmp_path, whisper):
    path = tmp_path / "sample.wav"
    path.write_bytes(_recording()["file"][1])
    response = await tools._transcribe_file(path, "en", None)
    assert response["model"] == "small"
    whisper.transcribe.assert_awaited_once_with(str(path), "en", "small")
    whisper._is_model_cached.return_value = False
    with pytest.raises(ValueError, match=r"medium.*not yet downloaded"):
        await tools._transcribe_file(path, "en", "medium")
    whisper.load_model_async.assert_not_called()


async def test_pending_download_deduplicates_and_failed_download_can_retry(client, whisper, monkeypatch):
    tasks = TaskManager()
    monkeypatch.setattr(transcription, "get_task_manager", lambda: tasks)
    whisper._is_model_cached.return_value = False
    whisper.load_model_async = AsyncMock(side_effect=RuntimeError("offline"))
    queued = []
    monkeypatch.setattr(transcription, "create_background_task", queued.append)
    try:
        for _ in range(2):
            response = await client.post("/transcribe", files=_recording())
            assert response.status_code == 202
            assert response.json()["detail"]["model_name"] == "whisper-small"
        assert len(queued) == 1
        await queued.pop()
        assert tasks.get_active_downloads()[0].error == "offline"
        whisper.load_model_async.side_effect = asyncio.CancelledError()
        assert (await client.post("/transcribe", files=_recording())).status_code == 202
        with pytest.raises(asyncio.CancelledError):
            await queued.pop()
        assert tasks.get_pending_downloads() == []
        whisper.load_model_async.side_effect = None
        assert (await client.post("/transcribe", files=_recording())).status_code == 202
        await queued.pop()
        assert tasks.get_active_downloads() == []
        whisper.transcribe.assert_not_called()
    finally:
        for task in queued:
            task.close()


async def test_oversize_sample_cleans_up_after_closing_file(client, monkeypatch, tmp_path):
    monkeypatch.setattr(profiles, "SAMPLE_MAX_FILE_SIZE", 5)
    response = await client.post("/profiles/p/samples", data={"reference_text": "sample"}, files=_recording())
    assert response.status_code == 413
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("endpoint", [profiles.add_profile_sample, transcription.transcribe_audio])
async def test_cancelled_upload_leaves_no_partial_recording(endpoint, tmp_path, monkeypatch):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    upload = Mock(filename="audio.wav", read=AsyncMock(side_effect=[b"partial", asyncio.CancelledError()]))
    args = ("p", upload, "draft", None) if endpoint is profiles.add_profile_sample else (upload, "en", "small")
    with pytest.raises(asyncio.CancelledError):
        await endpoint(*args)
    assert not list(tmp_path.iterdir())
