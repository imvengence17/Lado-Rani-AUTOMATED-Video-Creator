"""Shared pytest fixtures including real synthetic FFmpeg sample MP4 generation."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

# Configure isolated test environment BEFORE importing app
TEST_STORAGE = ROOT_DIR / "tests" / ".test_storage"
TEST_STORAGE.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{(TEST_STORAGE / 'test_ladorani.db').as_posix()}"
os.environ["STORAGE_DIR"] = str(TEST_STORAGE)
os.environ["CELERY_TASK_ALWAYS_EAGER"] = "true"
os.environ["API_TOKEN"] = "test-ladorani-token"
os.environ["DEFAULT_AI_PROVIDER"] = "local_test"

from app.core.config import get_settings  # noqa: E402

get_settings.cache_clear()

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.media.ffmpeg_utils import run_ffmpeg  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture()
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {"X-API-Token": "test-ladorani-token"}


@pytest.fixture(scope="session")
def sample_videos(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Generate real synthetic MP4 videos (with audio tone) using FFmpeg."""
    out_dir = tmp_path_factory.mktemp("sample_videos")
    ref_path = out_dir / "reference_sample.mp4"
    clip1_path = out_dir / "source_clip_1.mp4"
    clip2_path = out_dir / "source_clip_2.mp4"

    # Reference: 2.0s 640x360 with color bars + 440Hz sine tone
    rc1, out1 = run_ffmpeg(
        [
            "-f", "lavfi", "-i", "testsrc=duration=2.0:size=640x360:rate=24",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=2.0",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(ref_path),
        ]
    )
    assert rc1 == 0 and ref_path.exists(), f"Failed to create ref sample: {out1}"

    # Clip 1: 1.5s 640x480 blue/smpte + 523Hz tone
    rc2, out2 = run_ffmpeg(
        [
            "-f", "lavfi", "-i", "smptebars=duration=1.5:size=640x480:rate=24",
            "-f", "lavfi", "-i", "sine=frequency=523:duration=1.5",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clip1_path),
        ]
    )
    assert rc2 == 0 and clip1_path.exists(), f"Failed to create clip1 sample: {out2}"

    # Clip 2: 1.5s 640x480 color + 659Hz tone
    rc3, out3 = run_ffmpeg(
        [
            "-f", "lavfi", "-i", "color=c=purple:s=640x480:d=1.5:r=24",
            "-f", "lavfi", "-i", "sine=frequency=659:duration=1.5",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clip2_path),
        ]
    )
    assert rc3 == 0 and clip2_path.exists(), f"Failed to create clip2 sample: {out3}"

    return {"reference": ref_path, "clip1": clip1_path, "clip2": clip2_path}
