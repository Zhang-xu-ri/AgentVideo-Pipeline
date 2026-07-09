import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from app.core.config import settings


class SystemCheckService:
    def run(self) -> dict[str, Any]:
        checks = {
            "python": self._python_check(),
            "projectsRoot": self._path_check(settings.projects_root),
            "ffmpeg": self._binary_check(settings.ffmpeg_path),
            "ffprobe": self._binary_check(settings.ffprobe_path),
            "fasterWhisper": self._module_check("faster_whisper"),
        }
        ready = checks["python"]["ok"] and checks["projectsRoot"]["ok"] and checks["ffmpeg"]["ok"] and checks["ffprobe"]["ok"]
        return {"ready": ready, "checks": checks}

    def _python_check(self) -> dict[str, Any]:
        version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
        ok = sys.version_info >= (3, 10)
        message = "OK" if ok else "Python 3.10+ required"
        return {"ok": ok, "version": version, "message": message}

    def _path_check(self, path: Path) -> dict[str, Any]:
        exists = path.exists()
        writable = exists and os.access(path, os.W_OK)
        return {"ok": exists and writable, "path": str(path), "exists": exists, "writable": writable}

    def _binary_check(self, configured_path: str) -> dict[str, Any]:
        resolved = shutil.which(configured_path) or configured_path
        try:
            completed = subprocess.run(
                [resolved, "-version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (FileNotFoundError, OSError) as exc:
            return {"ok": False, "path": configured_path, "resolved": None, "message": str(exc)}
        except subprocess.TimeoutExpired:
            return {"ok": False, "path": configured_path, "resolved": resolved, "message": "Version check timed out"}

        first_line = (completed.stdout or completed.stderr).splitlines()
        return {
            "ok": completed.returncode == 0,
            "path": configured_path,
            "resolved": resolved,
            "version": first_line[0] if first_line else "",
        }

    def _module_check(self, module_name: str) -> dict[str, Any]:
        spec = importlib.util.find_spec(module_name)
        return {
            "ok": spec is not None,
            "module": module_name,
            "message": "Optional; required only for real ASR" if spec is None else "Installed",
        }
