import os
import shutil
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
TEST_PROJECTS = ROOT / ".test-projects"

if TEST_PROJECTS.exists():
    shutil.rmtree(TEST_PROJECTS)
TEST_PROJECTS.mkdir(parents=True)

os.environ["AGENT_VIDEO_PROJECTS_ROOT"] = str(TEST_PROJECTS)
sys.path.insert(0, str(BACKEND))

from app.main import app  # noqa: E402
from app.services.job_service import JobService  # noqa: E402
from app.services.planner import RuleBasedPlanner  # noqa: E402
from app.services.project_service import ProjectService  # noqa: E402
from app.services.system_check import SystemCheckService  # noqa: E402
from app.services.template_service import TemplateService  # noqa: E402
from app.services.timeline_commands import TimelineCommandService  # noqa: E402
from app.services.transcript_service import TranscriptService  # noqa: E402


class CoreWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.assets = [
            {
                "id": "asset_1",
                "path": "C:/tmp/fake_1.mp4",
                "type": "video",
                "duration": 8,
                "width": 1080,
                "height": 1920,
            }
        ]
        self.timeline = RuleBasedPlanner().generate("test", "hello um world\nsecond line", self.assets)

    def test_required_routes_are_registered(self) -> None:
        route_paths = {getattr(route, "path", "") for route in app.routes}
        required = {
            "/api/agent/capabilities",
            "/api/system/check",
            "/api/projects/{project_id}/jobs",
            "/api/projects/{project_id}/jobs/{job_id}",
            "/api/projects/{project_id}/jobs/render",
            "/api/projects/{project_id}/jobs/batch-export",
            "/api/projects/{project_id}/jobs/asr",
        }
        self.assertFalse(required - route_paths)

    def test_timeline_transcript_and_template(self) -> None:
        transcript = TranscriptService().from_timeline(self.timeline)
        templated = TemplateService().apply(self.timeline, "horizontal_review")

        self.assertEqual(len(self.timeline["clips"]), 2)
        self.assertGreater(len(transcript["words"]), 0)
        self.assertEqual(templated["export"]["width"], 1920)
        self.assertEqual(templated["metadata"]["template"], "horizontal_review")

    def test_remove_transcript_words_cuts_timeline_and_captions(self) -> None:
        updated, ranges = TimelineCommandService().remove_transcript_words(
            self.timeline,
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

        self.assertEqual(ranges, [{"start": 0.8, "end": 1.0}])
        self.assertLess(updated["project"]["duration"], self.timeline["project"]["duration"])
        self.assertTrue(all("um" not in caption["text"].lower() for caption in updated["captions"]))

    def test_job_lifecycle_and_listing(self) -> None:
        project_dir = TEST_PROJECTS / "job-test"
        project_dir.mkdir(exist_ok=True)
        service = JobService()
        first = service.create(project_dir, "render", {})
        second = service.create(project_dir, "asr_transcribe", {})

        service.mark_running(project_dir, first["id"])
        service.mark_success(project_dir, first["id"], {"output": "final.mp4"})
        service.mark_failed(project_dir, second["id"], "missing media")

        jobs = service.list_jobs(project_dir)
        saved_first = service.get(project_dir, first["id"])
        saved_second = service.get(project_dir, second["id"])

        self.assertEqual(len(jobs), 2)
        self.assertEqual(saved_first["status"], "success")
        self.assertEqual(saved_first["result"]["output"], "final.mp4")
        self.assertEqual(saved_second["status"], "failed")
        self.assertEqual(saved_second["error"], "missing media")

    def test_project_service_creates_expected_files(self) -> None:
        project = ProjectService(TEST_PROJECTS).create_project("unit demo")
        project_dir = Path(project["path"])

        self.assertTrue((project_dir / "project.json").exists())
        self.assertTrue((project_dir / "outputs").exists())
        self.assertTrue((project_dir / "logs").exists())
        self.assertTrue((project_dir / "versions").exists())

    def test_system_check_shape(self) -> None:
        result = SystemCheckService().run()

        self.assertIn("ready", result)
        self.assertIn("checks", result)
        self.assertIn("python", result["checks"])
        self.assertIn("ffmpeg", result["checks"])
        self.assertIn("ffprobe", result["checks"])


if __name__ == "__main__":
    try:
        unittest.main(verbosity=2)
    finally:
        if TEST_PROJECTS.exists():
            shutil.rmtree(TEST_PROJECTS)
