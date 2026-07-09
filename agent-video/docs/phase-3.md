# Phase 3: Agent-Ready Jobs

Phase 3 keeps the product as a workflow console, not a realtime editor.

## Positioning

Make long-running work observable and make the project easier for Codex/Hermes-style agents to operate.

## What Is In Scope

- Local job records for render, batch export, and ASR.
- Agent-readable capability manifest.
- Vue job panel for queueing and checking status.
- Smoke test coverage for route wiring, timeline logic, command edits, and job persistence.

## What Is Out Of Scope

- Distributed queue infrastructure.
- Multi-agent orchestration.
- Realtime preview timeline.
- Plugin marketplace.

## Acceptance

```powershell
python scripts\smoke.py
cd frontend
npm run build
```

The UI should show `Runtime Check` and `Jobs`. Missing FFmpeg should be reported by runtime check instead of failing silently during render.
