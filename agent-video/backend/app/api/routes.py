import re
import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.core.config import settings
from app.renderer.ffmpeg import FFmpegRenderer
from app.services.asr_service import ASRService
from app.services.asset_scanner import AssetScanner
from app.services.job_service import JobService
from app.services.planner import RuleBasedPlanner
from app.services.project_service import ProjectService
from app.services.silence_service import SilenceService
from app.services.system_check import SystemCheckService
from app.services.template_service import TemplateService
from app.services.timeline_commands import TimelineCommandService
from app.services.transcript_service import TranscriptService

router = APIRouter(prefix="/api")

project_service = ProjectService(settings.projects_root)
asset_scanner = AssetScanner()
planner = RuleBasedPlanner()
renderer = FFmpegRenderer()
asr = ASRService()
jobs = JobService()
silence = SilenceService()
system_check = SystemCheckService()
templates = TemplateService()
transcripts = TranscriptService()
commands = TimelineCommandService()


class CreateProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class ScanAssetsRequest(BaseModel):
    folder: str


class GenerateTimelineRequest(BaseModel):
    script: str = Field(min_length=1)


class RenderRequest(BaseModel):
    timeline_path: str | None = None


class UpdateTimelineRequest(BaseModel):
    timeline: dict


class UpdateCaptionRequest(BaseModel):
    caption_id: str
    text: str


class ReorderSegmentsRequest(BaseModel):
    clip_ids: list[str]


class ApplyTemplateRequest(BaseModel):
    template_id: str


class BatchExportRequest(BaseModel):
    template_ids: list[str]


class RemoveWordsRequest(BaseModel):
    words: list[str]


class ASRTranscribeRequest(BaseModel):
    media_path: str | None = None
    model_size: str = "small"
    device: str = "cpu"
    compute_type: str = "int8"
    language: str | None = None


class RemoveTranscriptWordsRequest(BaseModel):
    words: list[str] = Field(default_factory=list)
    indices: list[int] = Field(default_factory=list)
    padding: float = 0.04


class DetectSilenceRequest(BaseModel):
    media_path: str | None = None
    noise_db: int = -35
    min_duration: float = 0.4


class RemoveSilenceRequest(BaseModel):
    ranges: list[dict[str, float]] | None = None
    media_path: str | None = None
    noise_db: int = -35
    min_duration: float = 0.4


@router.get("/agent/capabilities")
def agent_capabilities() -> dict:
    return {
        "name": "Agent Video Pipeline",
        "version": "0.3",
        "principles": ["structured timeline", "audited commands", "local files", "ffmpeg render"],
        "commands": [
            "update_caption",
            "reorder_segments",
            "apply_template",
            "remove_words",
            "remove_transcript_words",
            "remove_silence",
        ],
        "jobs": ["render", "batch_export", "asr_transcribe"],
        "keyFiles": ["timeline.json", "assets.json", "transcript.json", "render.log"],
    }


@router.get("/system/check")
def system_check_status() -> dict:
    return system_check.run()


@router.post("/projects")
def create_project(request: CreateProjectRequest) -> dict:
    return project_service.create_project(request.name)


@router.get("/projects")
def list_projects() -> list[dict]:
    return project_service.list_projects()


@router.get("/projects/{project_id}")
def get_project(project_id: str) -> dict:
    project = project_service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.post("/projects/{project_id}/scan-assets")
def scan_assets(project_id: str, request: ScanAssetsRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    assets = asset_scanner.scan_folder(Path(request.folder))
    asset_file = project_service.write_json(project_dir, "assets.json", {"assets": assets})
    return {"assets": assets, "assetFile": str(asset_file)}


@router.post("/projects/{project_id}/upload-assets")
def upload_assets(project_id: str, files: list[UploadFile] = File(...)) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    input_dir = project_dir / "inputs"
    input_dir.mkdir(exist_ok=True)

    saved_paths = []
    for uploaded in files:
        original_name = Path(uploaded.filename or "asset").name
        safe_name = re.sub(r"[^a-zA-Z0-9\u4e00-\u9fa5._-]+", "_", original_name).strip("._")
        if not safe_name:
            safe_name = "asset"
        target = input_dir / f"{uuid.uuid4().hex[:8]}_{safe_name}"
        with target.open("wb") as output:
            shutil.copyfileobj(uploaded.file, output)
        saved_paths.append(target)

    assets = asset_scanner.scan_paths(saved_paths)
    asset_file = project_service.write_json(project_dir, "assets.json", {"assets": assets})
    return {"assets": assets, "assetFile": str(asset_file), "uploaded": len(saved_paths)}


@router.post("/projects/{project_id}/generate-timeline")
def generate_timeline(project_id: str, request: GenerateTimelineRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    assets_payload = project_service.read_json(project_dir, "assets.json", default={"assets": []})
    timeline = planner.generate(project_id, request.script, assets_payload["assets"])
    timeline_file = project_service.write_json(project_dir, "timeline.json", timeline)
    return {"timeline": timeline, "timelineFile": str(timeline_file)}


@router.get("/projects/{project_id}/timeline")
def get_timeline(project_id: str) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    return project_service.read_json(project_dir, "timeline.json")


@router.put("/projects/{project_id}/timeline")
def update_timeline(project_id: str, request: UpdateTimelineRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline_file = project_service.write_json(project_dir, "timeline.json", request.timeline)
    return {"timeline": request.timeline, "timelineFile": str(timeline_file)}


@router.get("/templates")
def list_templates() -> list[dict]:
    return templates.list_templates()


@router.post("/projects/{project_id}/transcript/from-timeline")
def transcript_from_timeline(project_id: str) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    transcript = transcripts.from_timeline(timeline)
    transcript_file = project_service.write_json(project_dir, "transcript.json", transcript)
    return {"transcript": transcript, "transcriptFile": str(transcript_file)}


@router.get("/projects/{project_id}/transcript")
def get_transcript(project_id: str) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    return project_service.read_json(project_dir, "transcript.json", default={"source": None, "segments": [], "words": []})


@router.post("/projects/{project_id}/asr/transcribe")
def asr_transcribe(project_id: str, request: ASRTranscribeRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    media_path = Path(request.media_path) if request.media_path else project_dir / "outputs" / "final.mp4"
    if not media_path.exists():
        raise HTTPException(status_code=404, detail=f"Media file not found: {media_path}")
    try:
        transcript = asr.transcribe(
            media_path=media_path,
            model_size=request.model_size,
            device=request.device,
            compute_type=request.compute_type,
            language=request.language,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    transcript_file = project_service.write_json(project_dir, "transcript.json", transcript)
    return {"transcript": transcript, "transcriptFile": str(transcript_file)}


@router.get("/projects/{project_id}/jobs")
def list_jobs(project_id: str) -> list[dict]:
    project_dir = project_service.require_project_dir(project_id)
    return jobs.list_jobs(project_dir)


@router.get("/projects/{project_id}/jobs/{job_id}")
def get_job(project_id: str, job_id: str) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    try:
        return jobs.get(project_dir, job_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/projects/{project_id}/jobs/render")
def queue_render_job(project_id: str, request: RenderRequest, background_tasks: BackgroundTasks) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    job = jobs.create(project_dir, "render", request.model_dump())
    background_tasks.add_task(_run_render_job, project_id, job["id"], request.timeline_path)
    return job


@router.post("/projects/{project_id}/jobs/batch-export")
def queue_batch_export_job(project_id: str, request: BatchExportRequest, background_tasks: BackgroundTasks) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    job = jobs.create(project_dir, "batch_export", request.model_dump())
    background_tasks.add_task(_run_batch_export_job, project_id, job["id"], request.template_ids)
    return job


@router.post("/projects/{project_id}/jobs/asr")
def queue_asr_job(project_id: str, request: ASRTranscribeRequest, background_tasks: BackgroundTasks) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    job = jobs.create(project_dir, "asr_transcribe", request.model_dump())
    background_tasks.add_task(_run_asr_job, project_id, job["id"], request.model_dump())
    return job


@router.post("/projects/{project_id}/commands/update-caption")
def command_update_caption(project_id: str, request: UpdateCaptionRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    commands.snapshot(project_dir, timeline, "before_update_caption")
    updated = commands.update_caption(timeline, request.caption_id, request.text)
    timeline_file = project_service.write_json(project_dir, "timeline.json", updated)
    return {"timeline": updated, "timelineFile": str(timeline_file)}


@router.post("/projects/{project_id}/commands/reorder-segments")
def command_reorder_segments(project_id: str, request: ReorderSegmentsRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    commands.snapshot(project_dir, timeline, "before_reorder_segments")
    updated = commands.reorder_segments(timeline, request.clip_ids)
    timeline_file = project_service.write_json(project_dir, "timeline.json", updated)
    return {"timeline": updated, "timelineFile": str(timeline_file)}


@router.post("/projects/{project_id}/commands/apply-template")
def command_apply_template(project_id: str, request: ApplyTemplateRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    commands.snapshot(project_dir, timeline, "before_apply_template")
    updated = templates.apply(timeline, request.template_id)
    timeline_file = project_service.write_json(project_dir, "timeline.json", updated)
    return {"timeline": updated, "timelineFile": str(timeline_file)}


@router.post("/projects/{project_id}/commands/remove-words")
def command_remove_words(project_id: str, request: RemoveWordsRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    commands.snapshot(project_dir, timeline, "before_remove_words")
    updated = commands.remove_words(timeline, request.words)
    timeline_file = project_service.write_json(project_dir, "timeline.json", updated)
    transcript = transcripts.from_timeline(updated)
    project_service.write_json(project_dir, "transcript.json", transcript)
    return {"timeline": updated, "transcript": transcript, "timelineFile": str(timeline_file)}


@router.post("/projects/{project_id}/commands/remove-transcript-words")
def command_remove_transcript_words(project_id: str, request: RemoveTranscriptWordsRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    transcript = project_service.read_json(project_dir, "transcript.json", default={"source": None, "segments": [], "words": []})
    if not transcript.get("words"):
        raise HTTPException(status_code=400, detail="Transcript has no word timestamps. Run ASR first.")
    if not request.words and not request.indices:
        raise HTTPException(status_code=400, detail="Provide words or word indices to remove.")

    commands.snapshot(project_dir, timeline, "before_remove_transcript_words")
    updated, ranges = commands.remove_transcript_words(
        timeline,
        transcript,
        words=request.words,
        indices=request.indices,
        padding=request.padding,
    )
    timeline_file = project_service.write_json(project_dir, "timeline.json", updated)
    updated_transcript = transcripts.from_timeline(updated)
    project_service.write_json(project_dir, "transcript.json", updated_transcript)
    project_service.write_json(project_dir, "transcript_after_word_cut.json", updated_transcript)
    return {
        "timeline": updated,
        "ranges": ranges,
        "transcript": updated_transcript,
        "timelineFile": str(timeline_file),
    }


@router.post("/projects/{project_id}/silence/detect")
def detect_silence(project_id: str, request: DetectSilenceRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    media_path = Path(request.media_path) if request.media_path else project_dir / "outputs" / "final.mp4"
    if not media_path.exists():
        raise HTTPException(status_code=404, detail=f"Media file not found: {media_path}")
    result = silence.detect(media_path, request.noise_db, request.min_duration)
    project_service.write_json(project_dir, "silence.json", result)
    project_service.write_text(project_dir, "silence.log", result.get("log", ""))
    return result


@router.post("/projects/{project_id}/commands/remove-silence")
def command_remove_silence(project_id: str, request: RemoveSilenceRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    ranges = request.ranges
    detection = None
    if ranges is None:
        media_path = Path(request.media_path) if request.media_path else project_dir / "outputs" / "final.mp4"
        if not media_path.exists():
            raise HTTPException(status_code=404, detail=f"Media file not found: {media_path}")
        detection = silence.detect(media_path, request.noise_db, request.min_duration)
        ranges = detection["ranges"]
        project_service.write_json(project_dir, "silence.json", detection)
        project_service.write_text(project_dir, "silence.log", detection.get("log", ""))

    commands.snapshot(project_dir, timeline, "before_remove_silence")
    updated = commands.remove_ranges(timeline, ranges, command="remove_silence")
    timeline_file = project_service.write_json(project_dir, "timeline.json", updated)
    transcript = transcripts.from_timeline(updated)
    project_service.write_json(project_dir, "transcript.json", transcript)
    return {"timeline": updated, "transcript": transcript, "ranges": ranges, "detection": detection, "timelineFile": str(timeline_file)}


@router.post("/projects/{project_id}/render")
def render(project_id: str, request: RenderRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline_path = Path(request.timeline_path) if request.timeline_path else project_dir / "timeline.json"
    timeline = project_service.read_json_file(timeline_path)
    output_dir = project_dir / "outputs"
    output_dir.mkdir(exist_ok=True)
    result = renderer.render_timeline(timeline, output_dir / "final.mp4")
    project_service.write_text(project_dir, "render.log", result["log"])
    return result


@router.post("/projects/{project_id}/batch-export")
def batch_export(project_id: str, request: BatchExportRequest) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    timeline = project_service.read_json(project_dir, "timeline.json")
    output_dir = project_dir / "outputs"
    output_dir.mkdir(exist_ok=True)
    results = []
    for template_id in request.template_ids:
        templated = templates.apply(timeline, template_id)
        output_path = output_dir / f"{template_id}.mp4"
        result = renderer.render_timeline(templated, output_path)
        project_service.write_text(project_dir, f"render_{template_id}.log", result["log"])
        results.append({"templateId": template_id, **result})
    return {"results": results}


def _run_render_job(project_id: str, job_id: str, timeline_path_raw: str | None) -> None:
    project_dir = project_service.require_project_dir(project_id)
    jobs.mark_running(project_dir, job_id)
    try:
        timeline_path = Path(timeline_path_raw) if timeline_path_raw else project_dir / "timeline.json"
        timeline = project_service.read_json_file(timeline_path)
        output_dir = project_dir / "outputs"
        output_dir.mkdir(exist_ok=True)
        result = renderer.render_timeline(timeline, output_dir / "final.mp4")
        project_service.write_text(project_dir, "render.log", result["log"])
        if result.get("status") == "success":
            jobs.mark_success(project_dir, job_id, result)
        else:
            jobs.mark_failed(project_dir, job_id, result.get("log", "Render failed"))
    except Exception as exc:
        jobs.mark_failed(project_dir, job_id, str(exc))


def _run_batch_export_job(project_id: str, job_id: str, template_ids: list[str]) -> None:
    project_dir = project_service.require_project_dir(project_id)
    jobs.mark_running(project_dir, job_id)
    try:
        timeline = project_service.read_json(project_dir, "timeline.json")
        output_dir = project_dir / "outputs"
        output_dir.mkdir(exist_ok=True)
        results = []
        for template_id in template_ids:
            templated = templates.apply(timeline, template_id)
            result = renderer.render_timeline(templated, output_dir / f"{template_id}.mp4")
            project_service.write_text(project_dir, f"render_{template_id}.log", result["log"])
            results.append({"templateId": template_id, **result})
        failed = [item for item in results if item.get("status") != "success"]
        if failed:
            jobs.mark_failed(project_dir, job_id, f"{len(failed)} export(s) failed")
        else:
            jobs.mark_success(project_dir, job_id, {"results": results})
    except Exception as exc:
        jobs.mark_failed(project_dir, job_id, str(exc))


def _run_asr_job(project_id: str, job_id: str, payload: dict) -> None:
    project_dir = project_service.require_project_dir(project_id)
    jobs.mark_running(project_dir, job_id)
    try:
        media_path = Path(payload["media_path"]) if payload.get("media_path") else project_dir / "outputs" / "final.mp4"
        if not media_path.exists():
            raise FileNotFoundError(f"Media file not found: {media_path}")
        transcript = asr.transcribe(
            media_path=media_path,
            model_size=payload.get("model_size") or "small",
            device=payload.get("device") or "cpu",
            compute_type=payload.get("compute_type") or "int8",
            language=payload.get("language"),
        )
        transcript_file = project_service.write_json(project_dir, "transcript.json", transcript)
        jobs.mark_success(project_dir, job_id, {"transcript": transcript, "transcriptFile": str(transcript_file)})
    except Exception as exc:
        jobs.mark_failed(project_dir, job_id, str(exc))


@router.get("/projects/{project_id}/outputs/{filename}")
def get_output(project_id: str, filename: str) -> FileResponse:
    project_dir = project_service.require_project_dir(project_id)
    output_path = (project_dir / "outputs" / filename).resolve()
    outputs_dir = (project_dir / "outputs").resolve()
    if outputs_dir not in output_path.parents or not output_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found")
    return FileResponse(output_path)


@router.get("/projects/{project_id}/render-log")
def get_render_log(project_id: str) -> dict:
    project_dir = project_service.require_project_dir(project_id)
    log_path = project_dir / "render.log"
    if not log_path.exists():
        return {"log": ""}
    return {"log": log_path.read_text(encoding="utf-8", errors="replace")}
