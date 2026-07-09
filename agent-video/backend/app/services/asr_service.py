from pathlib import Path
from typing import Any


class ASRService:
    def transcribe(
        self,
        media_path: Path,
        model_size: str = "small",
        device: str = "cpu",
        compute_type: str = "int8",
        language: str | None = None,
    ) -> dict[str, Any]:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "faster-whisper is not installed. Install backend/requirements-asr.txt to enable real ASR."
            ) from exc

        model = WhisperModel(model_size, device=device, compute_type=compute_type)
        segments_iter, info = model.transcribe(
            str(media_path),
            language=language,
            word_timestamps=True,
            vad_filter=True,
        )

        segments = []
        words = []
        word_index = 0
        for segment in segments_iter:
            first_word_index = word_index
            segment_words = list(segment.words or [])
            if segment_words:
                for word in segment_words:
                    words.append(
                        {
                            "index": word_index,
                            "text": word.word.strip(),
                            "start": round(float(word.start), 3),
                            "end": round(float(word.end), 3),
                            "probability": round(float(word.probability or 0), 4),
                        }
                    )
                    word_index += 1
            segments.append(
                {
                    "firstWordIndex": first_word_index,
                    "text": segment.text.strip(),
                    "start": round(float(segment.start), 3),
                    "end": round(float(segment.end), 3),
                }
            )

        return {
            "source": "faster_whisper",
            "model": model_size,
            "language": getattr(info, "language", language),
            "duration": getattr(info, "duration", None),
            "segments": segments,
            "words": words,
        }

