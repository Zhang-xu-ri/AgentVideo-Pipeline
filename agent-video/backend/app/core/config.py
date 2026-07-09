import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    projects_root: Path
    ffmpeg_path: str
    ffprobe_path: str


def _default_projects_root() -> Path:
    configured = os.getenv("AGENT_VIDEO_PROJECTS_ROOT")
    if configured:
        return Path(configured)
    return Path.cwd() / "projects"


settings = Settings(
    projects_root=_default_projects_root(),
    ffmpeg_path=os.getenv("AGENT_VIDEO_FFMPEG", "ffmpeg"),
    ffprobe_path=os.getenv("AGENT_VIDEO_FFPROBE", "ffprobe"),
)

