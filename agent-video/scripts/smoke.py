import json
import os
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
SMOKE_PROJECTS = ROOT / ".smoke-projects"

if SMOKE_PROJECTS.exists():
    shutil.rmtree(SMOKE_PROJECTS)
SMOKE_PROJECTS.mkdir(parents=True)

os.environ["AGENT_VIDEO_PROJECTS_ROOT"] = str(SMOKE_PROJECTS)
sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402
from app.services.job_service import JobService  # noqa: E402
from app.services.planner import RuleBasedPlanner  # noqa: E402
from app.services.template_service import TemplateService  # noqa: E402
from app.services.timeline_commands import TimelineCommandService  # noqa: E402
from app.services.transcript_service import TranscriptService  # noqa: E402


def main() -> None:
    route_paths = {getattr(route, "path", "") for route in app.routes}
    required_routes = {
        "/health",
        "/api/agent/capabilities",
        "/api/system/check",
        "/api/templates",
        "/api/projects/{project_id}/jobs",
        "/api/projects/{project_id}/jobs/{job_id}",
        "/api/projects/{project_id}/jobs/render",
        "/api/projects/{project_id}/jobs/batch-export",
        "/api/projects/{project_id}/jobs/asr",
    }
    missing_routes = required_routes - route_paths
    assert not missing_routes, sorted(missing_routes)

    assets = [
        {
            "id": "asset_1",
            "path": "C:/tmp/fake_1.mp4",
            "type": "video",
            "duration": 8,
            "width": 1080,
            "height": 1920,
        }
    ]
    timeline = RuleBasedPlanner().generate("smoke", "hello um world\nsecond line", assets)
    transcript = TranscriptService().from_timeline(timeline)
    templated = TemplateService().apply(timeline, "horizontal_review")

    commands = TimelineCommandService()
    audio_cut, ranges = commands.remove_transcript_words(
        timeline,
        {
            "words": [
                {"index": 0, "text": "hello", "start": 0.0, "end": 0.8},
                {"index": 1, "text": "um,", "start": 0.8, "end": 1.0},
                {"index": 2, "text": "world", "start": 1.0, "end": 1.8},
            ]
        },
        words=["um"],
        padding=0.0,
    )

    assert len(timeline["clips"]) == 2
    assert transcript["words"]
    assert templated["export"]["width"] == 1920
    assert ranges == [{"start": 0.8, "end": 1.0}]
    assert audio_cut["project"]["duration"] < timeline["project"]["duration"]

    project_dir = SMOKE_PROJECTS / "job-smoke"
    project_dir.mkdir()
    job_service = JobService()
    job = job_service.create(project_dir, "render", {"timeline_path": None})
    job_service.mark_running(project_dir, job["id"])
    job_service.mark_success(project_dir, job["id"], {"status": "success"})
    saved_job = job_service.get(project_dir, job["id"])
    assert saved_job["status"] == "success"

    print(
        json.dumps(
            {
                "status": "ok",
                "clips": len(timeline["clips"]),
                "transcriptWords": len(transcript["words"]),
                "template": templated["metadata"]["template"],
                "jobStatus": saved_job["status"],
                "audioCutRanges": ranges,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    finally:
        if SMOKE_PROJECTS.exists():
            shutil.rmtree(SMOKE_PROJECTS)
