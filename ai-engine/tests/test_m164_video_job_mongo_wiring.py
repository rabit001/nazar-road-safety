from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
import pytest

from app.api.video_jobs import VideoJobManager
from app.api.video_repository import InMemoryVideoJobRepository, MongoVideoJobRepository
from app.api.videos import get_video_job_manager
from app.db.mongo import MongoConnectionManager, MongoSettings


def test_in_memory_fallback_when_mongo_unconfigured():
    fake_mgr = MongoConnectionManager(MongoSettings(uri=None))
    with patch("app.api.videos.get_mongo_manager", return_value=fake_mgr):
        jm = get_video_job_manager()
        assert isinstance(jm.repository, InMemoryVideoJobRepository)


def test_mongo_job_repo_injection_and_unavailable_503():
    fake_mgr = MongoConnectionManager(MongoSettings(uri="mongodb://localhost:27017"))
    fake_mgr.job_repository = None

    with patch("app.api.videos.get_mongo_manager", return_value=fake_mgr):
        with pytest.raises(HTTPException) as exc_info:
            get_video_job_manager()
        assert exc_info.value.status_code == 503

    mock_job_repo = MongoVideoJobRepository(MagicMock())
    fake_mgr.job_repository = mock_job_repo
    with patch("app.api.videos.get_mongo_manager", return_value=fake_mgr):
        jm = get_video_job_manager()
        assert jm.repository is mock_job_repo


def test_mongo_connection_manager_initializes_both_repositories(monkeypatch):
    ev_col = MagicMock()
    job_col = MagicMock()
    db = {"risk_events": ev_col, "video_jobs": job_col}
    client = MagicMock()
    client.__getitem__.return_value = db
    client.admin.command.return_value = {"ok": 1}

    import sys

    monkeypatch.setitem(sys.modules, "pymongo", SimpleNamespace(MongoClient=MagicMock(return_value=client)))
    mgr = MongoConnectionManager(MongoSettings(uri="mongodb://localhost:27017"))
    repo = mgr.connect()
    assert repo is not None
    assert isinstance(mgr.job_repository, MongoVideoJobRepository)
    assert job_col.create_index.call_count == 3
    mgr.close()
    assert mgr.job_repository is None
