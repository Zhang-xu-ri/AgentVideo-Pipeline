import json
import re
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class TimelineCommandService:
    def snapshot(self, project_dir: Path, timeline: dict[str, Any], reason: str) -> Path:
        versions_dir = project_dir / "versions"
        versions_dir.mkdir(exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        path = versions_dir / f"{stamp}_{reason}.json"
        path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    def update_caption(self, timeline: dict[str, Any], caption_id: str, text: str) -> dict[str, Any]:
        updated = deepcopy(timeline)
        for caption in updated.get("captions", []):
            if caption.get("id") == caption_id:
                caption["text"] = text
                self._record(updated, "update_caption", {"captionId": caption_id})
                return updated
        raise ValueError(f"Caption not found: {caption_id}")

    def reorder_segments(self, timeline: dict[str, Any], clip_ids: list[str]) -> dict[str, Any]:
        updated = deepcopy(timeline)
        clips = updated.get("clips", [])
        captions = updated.get("captions", [])
        clips_by_id = {clip["id"]: clip for clip in clips}
        if set(clip_ids) != set(clips_by_id):
            raise ValueError("clip_ids must include every clip exactly once")

        original_pairs = list(zip(clips, captions))
        caption_by_clip = {clip["id"]: caption for clip, caption in original_pairs if caption}
        current_time = 0.0
        new_clips = []
        new_captions = []
        for clip_id in clip_ids:
            clip = deepcopy(clips_by_id[clip_id])
            caption = deepcopy(caption_by_clip.get(clip_id))
            duration = float(clip.get("duration", 0))
            clip["start"] = current_time
            new_clips.append(clip)
            if caption:
                caption["start"] = current_time
                caption["duration"] = duration
                new_captions.append(caption)
            current_time += duration

        updated["clips"] = new_clips
        updated["captions"] = new_captions
        updated.setdefault("project", {})["duration"] = current_time
        self._record(updated, "reorder_segments", {"clipIds": clip_ids})
        return updated

    def remove_words(self, timeline: dict[str, Any], word_texts: list[str]) -> dict[str, Any]:
        updated = deepcopy(timeline)
        targets = [word.strip() for word in word_texts if word.strip()]
        for caption in updated.get("captions", []):
            caption["text"] = self._remove_words_from_text(str(caption.get("text", "")), targets)
        self._record(updated, "remove_words", {"words": sorted({word.lower() for word in targets})})
        return updated

    def remove_ranges(
        self,
        timeline: dict[str, Any],
        ranges: list[dict[str, float]],
        command: str = "remove_ranges",
    ) -> dict[str, Any]:
        updated = deepcopy(timeline)
        normalized_ranges = self._merge_ranges(ranges)
        if not normalized_ranges:
            self._record(updated, command, {"ranges": []})
            return updated

        captions_by_clip = {
            clip.get("id"): caption
            for clip, caption in zip(updated.get("clips", []), updated.get("captions", []))
            if caption
        }
        new_clips = []
        new_captions = []
        current_time = 0.0

        for clip in updated.get("clips", []):
            clip_start = float(clip.get("start", 0))
            clip_duration = float(clip.get("duration", 0))
            clip_end = clip_start + clip_duration
            keep_ranges = self._subtract_ranges(clip_start, clip_end, normalized_ranges)
            source_trim_start = float(clip.get("trimStart", 0))
            caption = captions_by_clip.get(clip.get("id"))

            for keep_start, keep_end in keep_ranges:
                duration = keep_end - keep_start
                if duration <= 0.05:
                    continue
                new_clip = deepcopy(clip)
                new_clip["id"] = "clip_" + uuid.uuid4().hex[:10]
                new_clip["start"] = round(current_time, 3)
                new_clip["duration"] = round(duration, 3)
                new_clip["trimStart"] = round(source_trim_start + (keep_start - clip_start), 3)
                new_clip["trimEnd"] = round(new_clip["trimStart"] + duration, 3)
                new_clips.append(new_clip)

                if caption:
                    new_caption = deepcopy(caption)
                    new_caption["id"] = "caption_" + uuid.uuid4().hex[:10]
                    new_caption["start"] = round(current_time, 3)
                    new_caption["duration"] = round(duration, 3)
                    new_captions.append(new_caption)

                current_time += duration

        updated["clips"] = new_clips
        updated["captions"] = new_captions
        updated.setdefault("project", {})["duration"] = round(current_time, 3)
        self._record(updated, command, {"ranges": normalized_ranges})
        return updated

    def remove_transcript_words(
        self,
        timeline: dict[str, Any],
        transcript: dict[str, Any],
        words: list[str] | None = None,
        indices: list[int] | None = None,
        padding: float = 0.04,
    ) -> tuple[dict[str, Any], list[dict[str, float]]]:
        targets = {self._normalize_word(word) for word in (words or []) if self._normalize_word(word)}
        target_indices = set(indices or [])
        ranges = []
        matched_words = []
        for word in transcript.get("words", []):
            text = self._normalize_word(str(word.get("text", "")))
            index = int(word.get("index", -1))
            if (targets and text in targets) or (target_indices and index in target_indices):
                start = max(0.0, float(word.get("start", 0)) - padding)
                end = max(start, float(word.get("end", start)) + padding)
                ranges.append({"start": round(start, 3), "end": round(end, 3)})
                matched_words.append({"text": text, "start": start, "end": end})
        caption_clean_timeline = deepcopy(timeline)
        self._remove_matched_words_from_captions(caption_clean_timeline, matched_words)
        updated = self.remove_ranges(caption_clean_timeline, ranges, command="remove_transcript_words")
        return updated, ranges

    def _merge_ranges(self, ranges: list[dict[str, float]]) -> list[dict[str, float]]:
        pairs = sorted((float(item["start"]), float(item["end"])) for item in ranges if float(item["end"]) > float(item["start"]))
        merged = []
        for start, end in pairs:
            if not merged or start > merged[-1][1]:
                merged.append([start, end])
            else:
                merged[-1][1] = max(merged[-1][1], end)
        return [{"start": round(start, 3), "end": round(end, 3)} for start, end in merged]

    def _subtract_ranges(self, start: float, end: float, remove_ranges: list[dict[str, float]]) -> list[tuple[float, float]]:
        keep = [(start, end)]
        for item in remove_ranges:
            remove_start = float(item["start"])
            remove_end = float(item["end"])
            next_keep = []
            for keep_start, keep_end in keep:
                if remove_end <= keep_start or remove_start >= keep_end:
                    next_keep.append((keep_start, keep_end))
                    continue
                if remove_start > keep_start:
                    next_keep.append((keep_start, min(remove_start, keep_end)))
                if remove_end < keep_end:
                    next_keep.append((max(remove_end, keep_start), keep_end))
            keep = next_keep
        return keep

    def _remove_matched_words_from_captions(self, timeline: dict[str, Any], matched_words: list[dict[str, float]]) -> None:
        if not matched_words:
            return

        for caption in timeline.get("captions", []):
            caption_start = float(caption.get("start", 0))
            caption_end = caption_start + float(caption.get("duration", 0))
            words_for_caption = {
                item["text"]
                for item in matched_words
                if float(item["start"]) < caption_end and float(item["end"]) > caption_start
            }
            if words_for_caption:
                caption["text"] = self._remove_words_from_text(str(caption.get("text", "")), words_for_caption)

    def _remove_words_from_text(self, text: str, words: set[str] | list[str]) -> str:
        if not text or not words:
            return text

        cjk_words = [word for word in words if re.search(r"[\u4e00-\u9fff]", word)]
        token_words = {self._normalize_word(word) for word in words if not re.search(r"[\u4e00-\u9fff]", word)}
        for word in sorted(cjk_words, key=len, reverse=True):
            text = text.replace(word, "")

        def replace_token(match: re.Match[str]) -> str:
            token = match.group(0)
            return "" if self._normalize_word(token) in token_words else token

        # This keeps punctuation/Chinese characters usable without requiring a full tokenizer.
        updated = re.sub(r"[\w\u4e00-\u9fff]+", replace_token, text, flags=re.UNICODE)
        return re.sub(r"\s{2,}", " ", updated).strip()

    def _normalize_word(self, text: str) -> str:
        return re.sub(r"^[^\w\u4e00-\u9fff]+|[^\w\u4e00-\u9fff]+$", "", text.lower(), flags=re.UNICODE)

    def _record(self, timeline: dict[str, Any], command: str, payload: dict[str, Any]) -> None:
        timeline.setdefault("operations", []).append(
            {
                "id": "op_" + uuid.uuid4().hex[:10],
                "command": command,
                "payload": payload,
                "createdAt": datetime.now(timezone.utc).isoformat(),
            }
        )
