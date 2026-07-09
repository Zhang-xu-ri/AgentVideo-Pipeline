# Agent Video Pipeline

Windows-first AI video automation workspace.

Phase 1 turns a local media folder and script into a structured `timeline.json`, then renders a vertical MP4 with FFmpeg. Phase 2 adds command-style editing, templates, transcript data, batch export, and silence-range editing while still avoiding a heavy realtime timeline editor. Phase 3 adds lightweight job records and an Agent-readable capability endpoint without introducing a heavy queue system.

## What Works Now

- Create local projects.
- Scan media folders for video, audio, and image assets.
- Generate `timeline.json` from script paragraphs.
- Render multiple clips into one MP4.
- Burn ASS captions into the final video.
- Update `timeline.json` and re-render.
- Preview output through a minimal Vue console.
- Generate transcript data from captions.
- Apply export templates.
- Use command endpoints for caption edits and segment ordering.
- Batch export multiple aspect ratios.
- Run real ASR with `faster-whisper` and save word-level timestamps.
- Cut transcript words from the audio timeline using ASR word timestamps.
- Detect silence ranges from rendered output with FFmpeg `silencedetect`.
- Remove detected silence ranges from the timeline with version snapshots.
- Check local runtime readiness from the API and Vue console.
- Queue render, batch export, and ASR as local job records.
- Expose Agent-readable capabilities for Codex/Hermes-style automation.

## Architecture

```text
Vue Console
  -> FastAPI API
      -> ProjectService       local project folders and JSON files
      -> JobService           lightweight local job status records
      -> AssetScanner         ffprobe metadata extraction
      -> RuleBasedPlanner     script paragraphs to timeline.json
      -> TranscriptService    captions to transcript/word rows
      -> ASRService           faster-whisper word-level transcription
      -> TemplateService      reusable export/caption presets
      -> TimelineCommands     audited edits and version snapshots
      -> SilenceService       ffmpeg silencedetect parser
      -> SystemCheckService   Python, FFmpeg, ffprobe, ASR readiness
      -> FFmpegRenderer       segment normalization, concat, ASS subtitle burn-in
```

## Requirements

- Python 3.10+
- FFmpeg and ffprobe on PATH, or configured through environment variables
- Node.js 18+ for the Vue console

```powershell
$env:AGENT_VIDEO_FFMPEG = "C:\path\to\ffmpeg.exe"
$env:AGENT_VIDEO_FFPROBE = "C:\path\to\ffprobe.exe"
```

`AGENT_VIDEO_FFPROBE` must point to `ffprobe.exe`, not `ffmpeg.exe`. If ffprobe is missing, asset scanning still lists files but records `probeError`, and duration/size metadata will be unavailable.

## Run Backend

```powershell
cd E:\your-video-workspace\agent-video\backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Optional real ASR support:

```powershell
pip install -r requirements-asr.txt
```

`faster-whisper` downloads the selected model on first use. For a CPU demo, start with `small`, `device=cpu`, and `compute_type=int8`.

Health check:

```text
http://127.0.0.1:8000/health
```

API docs:

```text
http://127.0.0.1:8000/docs
```

Runtime check:

```text
http://127.0.0.1:8000/api/system/check
```

## Smoke Test

Run this before demos or commits:

```powershell
cd E:\your-video-workspace\agent-video
python scripts\smoke.py
python scripts\test_core.py
```

These checks do not require real media or FFmpeg. They verify API wiring, timeline planning, transcript generation, template application, transcript-word cuts, job persistence, and project file creation. Full MP4 rendering still requires valid `ffmpeg.exe` and `ffprobe.exe`.

## Run Frontend

```powershell
cd E:\your-video-workspace\agent-video\frontend
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

## First Demo Target

1. Create a project.
2. Scan a local media folder.
3. Paste a 3-paragraph script.
4. Generate `timeline.json`.
5. Render an MP4.
6. Preview the output in the Vue console.
7. Edit a caption and save the timeline.
8. Run real ASR on `outputs/final.mp4`.
9. Cut filler words from the audio timeline and re-render.
10. Detect silence and remove selected ranges.
11. Batch export vertical, horizontal, and square versions.

## Timeline Schema Example

```json
{
  "project": {
    "id": "demo",
    "name": "demo",
    "fps": 30,
    "width": 1080,
    "height": 1920,
    "duration": 15
  },
  "assets": [
    {
      "id": "asset_001",
      "path": "E:/media/a.mp4",
      "type": "video",
      "duration": 12.4,
      "width": 1920,
      "height": 1080,
      "probeError": null
    }
  ],
  "tracks": [
    { "id": "track_video_1", "type": "video", "name": "Main Video" },
    { "id": "track_caption_1", "type": "caption", "name": "Captions" }
  ],
  "clips": [
    {
      "id": "clip_001",
      "assetId": "asset_001",
      "trackId": "track_video_1",
      "start": 0,
      "duration": 5,
      "trimStart": 0,
      "trimEnd": 5
    }
  ],
  "captions": [
    {
      "id": "caption_001",
      "start": 0,
      "duration": 5,
      "text": "First caption",
      "style": {}
    }
  ],
  "export": {
    "format": "mp4",
    "width": 1080,
    "height": 1920,
    "fps": 30
  }
}
```

## Phase 2 Command APIs

```text
GET  /api/templates
GET  /api/agent/capabilities
GET  /api/system/check
GET  /api/projects/{id}/jobs
GET  /api/projects/{id}/jobs/{job_id}
POST /api/projects/{id}/jobs/render
POST /api/projects/{id}/jobs/batch-export
POST /api/projects/{id}/jobs/asr
POST /api/projects/{id}/transcript/from-timeline
GET  /api/projects/{id}/transcript
POST /api/projects/{id}/asr/transcribe
POST /api/projects/{id}/commands/update-caption
POST /api/projects/{id}/commands/reorder-segments
POST /api/projects/{id}/commands/apply-template
POST /api/projects/{id}/commands/remove-words
POST /api/projects/{id}/commands/remove-transcript-words
POST /api/projects/{id}/silence/detect
POST /api/projects/{id}/commands/remove-silence
POST /api/projects/{id}/batch-export
```

Every command writes a version snapshot under the project `versions/` folder before changing `timeline.json`.

## Current Limits

- Original render/export/ASR endpoints are synchronous; V3 job endpoints record queued/running/success/failed state locally.
- Job execution uses FastAPI background tasks, not a durable distributed queue.
- The Vue console is a workflow dashboard, not a drag-and-drop timeline editor.
- ffprobe metadata depends on a valid ffprobe executable.
- Caption transcript can be generated without ASR, but real ASR requires optional `faster-whisper` dependencies and model download.
- `remove-words` edits caption text only; `remove-transcript-words` cuts timeline ranges from ASR word timestamps.
- Remove-silence works from detected timeline ranges and rewrites clips; it is not yet a waveform editor.
