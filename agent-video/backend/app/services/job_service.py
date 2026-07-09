import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class JobService:
    def create(self, project_dir: Path, job_type: str, payload: dict[str, Any]) -> dict[str, Any]:
        job = {
            "id": "job_" + uuid.uuid4().hex[:10],
            "type": job_type,
            "status": "queued",
            "payload": payload,
            "result": None,
            "error": None,
            "createdAt": self._now(),
            "updatedAt": self._now(),
        }
        self._write(project_dir, job)
        return job

    def list_jobs(self, project_dir: Path) -> list[dict[str, Any]]:
        jobs_dir = self._jobs_dir(project_dir)
        jobs = [json.loads(path.read_text(encoding="utf-8")) for path in jobs_dir.glob("*.json")]
        return sorted(jobs, key=lambda item: item.get("createdAt", ""), reverse=True)

    def get(self, project_dir: Path, job_id: str) -> dict[str, Any]:
        path = self._jobs_dir(project_dir) / f"{job_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"Job not found: {job_id}")
        return json.loads(path.read_text(encoding="utf-8"))

    def mark_running(self, project_dir: Path, job_id: str) -> dict[str, Any]:
        return self._update(project_dir, job_id, {"status": "running", "updatedAt": self._now()})

    def mark_success(self, project_dir: Path, job_id: str, result: dict[str, Any]) -> dict[str, Any]:
        return self._update(
            project_dir,
            job_id,
            {"status": "success", "result": result, "error": None, "updatedAt": self._now()},
        )

    def mark_failed(self, project_dir: Path, job_id: str, error: str) -> dict[str, Any]:
        return self._update(project_dir, job_id, {"status": "failed", "error": error, "updatedAt": self._now()})

    def _update(self, project_dir: Path, job_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        job = self.get(project_dir, job_id)
        job.update(changes)
        self._write(project_dir, job)
        return job

    def _write(self, project_dir: Path, job: dict[str, Any]) -> Path:
        path = self._jobs_dir(project_dir) / f"{job['id']}.json"
        path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def _jobs_dir(self, project_dir: Path) -> Path:
        jobs_dir = project_dir / "jobs"
        jobs_dir.mkdir(exist_ok=True)
        return jobs_dir

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()
