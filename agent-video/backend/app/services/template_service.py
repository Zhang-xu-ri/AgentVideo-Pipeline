from copy import deepcopy
from typing import Any


class TemplateService:
    def __init__(self) -> None:
        self.templates = {
            "vertical_short": {
                "id": "vertical_short",
                "name": "Vertical Short",
                "export": {"format": "mp4", "width": 1080, "height": 1920, "fps": 30},
                "captionStyle": {"position": "bottom", "fontSize": 42},
            },
            "horizontal_review": {
                "id": "horizontal_review",
                "name": "Horizontal Review",
                "export": {"format": "mp4", "width": 1920, "height": 1080, "fps": 30},
                "captionStyle": {"position": "bottom", "fontSize": 38},
            },
            "square_social": {
                "id": "square_social",
                "name": "Square Social",
                "export": {"format": "mp4", "width": 1080, "height": 1080, "fps": 30},
                "captionStyle": {"position": "bottom", "fontSize": 40},
            },
        }

    def list_templates(self) -> list[dict[str, Any]]:
        return list(self.templates.values())

    def apply(self, timeline: dict[str, Any], template_id: str) -> dict[str, Any]:
        template = self.templates.get(template_id)
        if not template:
            raise ValueError(f"Unknown template: {template_id}")

        updated = deepcopy(timeline)
        updated["export"] = deepcopy(template["export"])
        for caption in updated.get("captions", []):
            caption["style"] = {**template.get("captionStyle", {}), **caption.get("style", {})}
        updated.setdefault("metadata", {})["template"] = template_id
        return updated

