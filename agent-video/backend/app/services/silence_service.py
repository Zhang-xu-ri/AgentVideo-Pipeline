import re
import subprocess
from pathlib import Path
from typing import Any

from app.core.config import settings


class SilenceService:
    SILENCE_START = re.compile(r"silence_start:\s*([0-9.]+)")
    SILENCE_END = re.compile(r"silence_end:\s*([0-9.]+)")

    def detect(self, media_path: Path, noise_db: int = -35, min_duration: float = 0.4) -> dict[str, Any]:
        command = [
            settings.ffmpeg_path,
            "-hide_banner",
            "-i",
            str(media_path),
            "-af",
            f"silencedetect=noise={noise_db}dB:d={min_duration}",
            "-f",
            "null",
            "-",
        ]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, check=False)
        except FileNotFoundError:
            return {"ranges": [], "log": f"ffmpeg not found: {settings.ffmpeg_path}", "status": "failed"}

        log = "\n".join(part for part in [completed.stdout, completed.stderr] if part)
        ranges = self._parse_ranges(log)
        return {
            "status": "success" if completed.returncode == 0 else "failed",
            "ranges": ranges,
            "log": log,
            "command": command,
        }

    def _parse_ranges(self, log: str) -> list[dict[str, float]]:
        ranges = []
        current_start = None
        for line in log.splitlines():
            start_match = self.SILENCE_START.search(line)
            if start_match:
                current_start = float(start_match.group(1))
                continue
            end_match = self.SILENCE_END.search(line)
            if end_match and current_start is not None:
                end = float(end_match.group(1))
                if end > current_start:
                    ranges.append({"start": round(current_start, 3), "end": round(end, 3)})
                current_start = None
        return ranges

