# Phase 2 API Draft

Phase 2 adds command-style editing, transcript generation, real ASR hooks, audio-level word cuts, templates, and batch export.

## Runtime Check

```text
GET /api/system/check
```

Returns Python, project storage, FFmpeg, ffprobe, and optional ASR dependency status. Use this before demos to catch missing local dependencies early.

## Agent Capabilities

```text
GET /api/agent/capabilities
```

Returns a compact capability manifest for Codex/Hermes-style automation: supported commands, job types, and key project files.

## Jobs

V3 jobs are lightweight local JSON records. They are useful for long-running render, batch export, and ASR calls without introducing a full queue service.

```text
GET  /api/projects/{project_id}/jobs
GET  /api/projects/{project_id}/jobs/{job_id}
POST /api/projects/{project_id}/jobs/render
POST /api/projects/{project_id}/jobs/batch-export
POST /api/projects/{project_id}/jobs/asr
```

## List Templates

```text
GET /api/templates
```

## Create Transcript From Timeline Captions

```text
POST /api/projects/{project_id}/transcript/from-timeline
```

This derives transcript segments and approximate words from caption text. It works without ASR and is useful for command tests.

## Run Real ASR

```text
POST /api/projects/{project_id}/asr/transcribe
```

Default input is:

```text
projects/{project_id}/outputs/final.mp4
```

Request:

```json
{
  "model_size": "small",
  "device": "cpu",
  "compute_type": "int8",
  "language": "zh"
}
```

`language` can be `null` for auto-detect. This endpoint requires:

```powershell
pip install -r backend/requirements-asr.txt
```

It writes `transcript.json` with `source=faster_whisper`, segments, and word-level timestamps.

## Update Caption

```text
POST /api/projects/{project_id}/commands/update-caption
```

```json
{
  "caption_id": "caption_xxx",
  "text": "Updated caption"
}
```

## Reorder Segments

```text
POST /api/projects/{project_id}/commands/reorder-segments
```

```json
{
  "clip_ids": ["clip_1", "clip_2", "clip_3"]
}
```

`clip_ids` must include every clip exactly once. The command recomputes clip and caption start times.

## Apply Template

```text
POST /api/projects/{project_id}/commands/apply-template
```

```json
{
  "template_id": "vertical_short"
}
```

Available templates:

- `vertical_short`
- `horizontal_review`
- `square_social`

## Remove Words

```text
POST /api/projects/{project_id}/commands/remove-words
```

```json
{
  "words": ["um", "uh"]
}
```

This removes matching words from captions only.

## Remove Transcript Words From Audio Timeline

```text
POST /api/projects/{project_id}/commands/remove-transcript-words
```

Use ASR words:

```json
{
  "words": ["um", "uh"],
  "indices": [],
  "padding": 0.04
}
```

Or use exact word indices from `transcript.json`:

```json
{
  "words": [],
  "indices": [3, 9],
  "padding": 0.04
}
```

The command snapshots the previous timeline, converts word timestamps into remove ranges, subtracts those ranges from clips, recomputes starts, updates captions where possible, and writes a new `timeline.json`.

## Detect Silence

```text
POST /api/projects/{project_id}/silence/detect
```

```json
{
  "noise_db": -35,
  "min_duration": 0.4
}
```

By default this reads the rendered output:

```text
projects/{project_id}/outputs/final.mp4
```

It returns timeline-second ranges:

```json
{
  "ranges": [
    { "start": 1.2, "end": 2.1 }
  ]
}
```

## Remove Silence

```text
POST /api/projects/{project_id}/commands/remove-silence
```

Use previously detected ranges:

```json
{
  "ranges": [
    { "start": 1.2, "end": 2.1 }
  ]
}
```

Or omit `ranges` to detect from `outputs/final.mp4` and apply in one call:

```json
{
  "noise_db": -35,
  "min_duration": 0.4
}
```

The command snapshots the previous timeline, subtracts the ranges from clips, recomputes starts, and writes a new `timeline.json`.

## Batch Export

```text
POST /api/projects/{project_id}/batch-export
```

```json
{
  "template_ids": ["vertical_short", "horizontal_review"]
}
```

Outputs are written to:

```text
projects/{project_id}/outputs/{template_id}.mp4
```
