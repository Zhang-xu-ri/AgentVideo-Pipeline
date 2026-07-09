import uuid
from typing import Any


class RuleBasedPlanner:
    def generate(self, project_id: str, script: str, assets: list[dict[str, Any]]) -> dict[str, Any]:
        paragraphs = [item.strip() for item in script.splitlines() if item.strip()]
        usable_assets = [asset for asset in assets if asset["type"] in {"video", "image"}]
        clips = []
        captions = []
        current_time = 0.0
        default_duration = 5.0

        for index, paragraph in enumerate(paragraphs):
            if not usable_assets:
                break
            asset = usable_assets[index % len(usable_assets)]
            duration = min(asset.get("duration") or default_duration, default_duration)
            clip_id = "clip_" + uuid.uuid4().hex[:10]
            clips.append(
                {
                    "id": clip_id,
                    "assetId": asset["id"],
                    "trackId": "track_video_1",
                    "start": current_time,
                    "duration": duration,
                    "trimStart": 0,
                    "trimEnd": duration,
                }
            )
            captions.append(
                {
                    "id": "caption_" + uuid.uuid4().hex[:10],
                    "start": current_time,
                    "duration": duration,
                    "text": paragraph,
                    "style": {"position": "bottom", "fontSize": 42},
                }
            )
            current_time += duration

        return {
            "project": {
                "id": project_id,
                "name": project_id,
                "fps": 30,
                "width": 1080,
                "height": 1920,
                "duration": current_time,
            },
            "assets": assets,
            "tracks": [
                {"id": "track_video_1", "type": "video", "name": "Main Video"},
                {"id": "track_caption_1", "type": "caption", "name": "Captions"},
            ],
            "clips": clips,
            "captions": captions,
            "export": {"format": "mp4", "width": 1080, "height": 1920, "fps": 30},
        }

