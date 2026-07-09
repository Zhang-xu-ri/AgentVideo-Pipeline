import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ProjectService:
    def __init__(self, projects_root: Path):
        self.projects_root = projects_root
        self.projects_root.mkdir(parents=True, exist_ok=True)

    def create_project(self, name: str) -> dict[str, Any]:
        project_id = self._slugify(name) + "-" + uuid.uuid4().hex[:8]
        project_dir = self.projects_root / project_id
        project_dir.mkdir(parents=True, exist_ok=False)
        (project_dir / "outputs").mkdir()
        (project_dir / "logs").mkdir()
        (project_dir / "versions").mkdir()
        payload = {
            "id": project_id,
            "name": name,
            "createdAt": datetime.now(timezone.utc).isoformat(),
            "path": str(project_dir),
        }
        self.write_json(project_dir, "project.json", payload)
        return payload

    def list_projects(self) -> list[dict[str, Any]]:
        projects = []
        for project_file in self.projects_root.glob("*/project.json"):
            projects.append(self.read_json_file(project_file))
        return sorted(projects, key=lambda item: item.get("createdAt", ""), reverse=True)

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        project_dir = self.projects_root / project_id
        project_file = project_dir / "project.json"
        if not project_file.exists():
            return None
        return self.read_json_file(project_file)

    def require_project_dir(self, project_id: str) -> Path:
        project_dir = self.projects_root / project_id
        if not (project_dir / "project.json").exists():
            raise FileNotFoundError(f"Project not found: {project_id}")
        return project_dir

    def write_json(self, project_dir: Path, filename: str, payload: dict[str, Any]) -> Path:
        output = project_dir / filename
        output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return output

    def read_json(self, project_dir: Path, filename: str, default: dict | None = None) -> dict[str, Any]:
        path = project_dir / filename
        if not path.exists():
            if default is not None:
                return default
            raise FileNotFoundError(str(path))
        return self.read_json_file(path)

    def read_json_file(self, path: Path) -> dict[str, Any]:
        return json.loads(path.read_text(encoding="utf-8"))

    def write_text(self, project_dir: Path, filename: str, content: str) -> Path:
        output = project_dir / filename
        output.write_text(content, encoding="utf-8")
        return output

    def _slugify(self, name: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fa5]+", "-", name).strip("-").lower()
        return slug or "project"
