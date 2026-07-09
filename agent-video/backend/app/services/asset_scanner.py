import json
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

from app.core.config import settings


VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".aac", ".m4a", ".flac", ".ogg"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


class AssetScanner:
    def scan_folder(self, folder: Path) -> list[dict[str, Any]]:
        if not folder.exists():
            raise FileNotFoundError(str(folder))
        assets = []
        for path in sorted(folder.rglob("*")):
            if not path.is_file():
                continue
            media_type = self._media_type(path)
            if not media_type:
                continue
            metadata = self._probe(path)
            assets.append(
                {
                    "id": "asset_" + uuid.uuid4().hex[:10],
                    "path": str(path),
                    "type": media_type,
                    "duration": metadata.get("duration"),
                    "width": metadata.get("width"),
                    "height": metadata.get("height"),
                    "probeError": metadata.get("probeError"),
                    "thumbnail": None,
                }
            )
        return assets

    def scan_paths(self, paths: list[Path]) -> list[dict[str, Any]]:
        assets = []
        for path in paths:
            if not path.is_file():
                continue
            media_type = self._media_type(path)
            if not media_type:
                continue
            metadata = self._probe(path)
            assets.append(
                {
                    "id": "asset_" + uuid.uuid4().hex[:10],
                    "path": str(path),
                    "type": media_type,
                    "duration": metadata.get("duration"),
                    "width": metadata.get("width"),
                    "height": metadata.get("height"),
                    "probeError": metadata.get("probeError"),
                    "thumbnail": None,
                }
            )
        return assets

    def _media_type(self, path: Path) -> str | None:
        suffix = path.suffix.lower()
        if suffix in VIDEO_EXTENSIONS:
            return "video"
        if suffix in AUDIO_EXTENSIONS:
            return "audio"
        if suffix in IMAGE_EXTENSIONS:
            return "image"
        return None

    def _probe(self, path: Path) -> dict[str, Any]:
        if not self._looks_like_ffprobe(settings.ffprobe_path):
            return {
                "probeError": (
                    f"Configured ffprobe path does not look usable: {settings.ffprobe_path}. "
                    "Set AGENT_VIDEO_FFPROBE to ffprobe.exe, not ffmpeg.exe."
                )
            }
        command = [
            settings.ffprobe_path,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, check=True)
        except FileNotFoundError:
            return {"probeError": f"ffprobe not found: {settings.ffprobe_path}"}
        except subprocess.CalledProcessError as exc:
            message = exc.stderr.strip() or exc.stdout.strip() or "ffprobe failed without output"
            return {"probeError": message}

        data = json.loads(completed.stdout or "{}")
        duration = None
        if data.get("format", {}).get("duration"):
            duration = float(data["format"]["duration"])
        width = None
        height = None
        for stream in data.get("streams", []):
            if stream.get("codec_type") == "video":
                width = stream.get("width")
                height = stream.get("height")
                break
        return {"duration": duration, "width": width, "height": height}

    def _looks_like_ffprobe(self, configured_path: str) -> bool:
        executable = Path(configured_path).name.lower()
        if executable == "ffmpeg.exe" or executable == "ffmpeg":
            return False
        if executable == "ffprobe.exe" or executable == "ffprobe":
            return shutil.which(configured_path) is not None or Path(configured_path).exists()
        return True
