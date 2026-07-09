# Phase 1 API Draft

Base URL:

```text
http://127.0.0.1:8000
```

## Health

```text
GET /health
```

## Create Project

```text
POST /api/projects
```

```json
{
  "name": "demo-short"
}
```

## Scan Assets

```text
POST /api/projects/{project_id}/scan-assets
```

```json
{
  "folder": "E:\\剪映文件\\sample-assets"
}
```

## Generate Timeline

```text
POST /api/projects/{project_id}/generate-timeline
```

```json
{
  "script": "第一段文案\\n第二段文案\\n第三段文案"
}
```

## Render

```text
POST /api/projects/{project_id}/render
```

```json
{}
```

## Update Timeline

```text
PUT /api/projects/{project_id}/timeline
```

```json
{
  "timeline": {
    "project": {},
    "assets": [],
    "tracks": [],
    "clips": [],
    "captions": [],
    "export": {}
  }
}
```
