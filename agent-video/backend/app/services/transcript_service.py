import re
from typing import Any


class TranscriptService:
    def from_timeline(self, timeline: dict[str, Any]) -> dict[str, Any]:
        segments = []
        words = []
        word_index = 0
        for caption in timeline.get("captions", []):
            start = float(caption.get("start", 0))
            duration = float(caption.get("duration", 0))
            text = str(caption.get("text", "")).strip()
            if not text:
                continue
            tokens = self._split_words(text)
            token_duration = duration / max(len(tokens), 1)
            first_word_index = word_index
            for offset, token in enumerate(tokens):
                words.append(
                    {
                        "index": word_index,
                        "text": token,
                        "start": round(start + offset * token_duration, 3),
                        "end": round(start + (offset + 1) * token_duration, 3),
                        "captionId": caption.get("id"),
                    }
                )
                word_index += 1
            segments.append(
                {
                    "captionId": caption.get("id"),
                    "firstWordIndex": first_word_index,
                    "text": text,
                    "start": start,
                    "end": start + duration,
                }
            )
        return {"source": "timeline_captions", "segments": segments, "words": words}

    def _split_words(self, text: str) -> list[str]:
        tokens = re.findall(r"[\w\u4e00-\u9fff]+|[^\s]", text, flags=re.UNICODE)
        return tokens or [text]

