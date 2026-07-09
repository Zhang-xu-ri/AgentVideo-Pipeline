import shlex
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from app.core.config import settings


class FFmpegRenderer:
    def render_timeline(self, timeline: dict[str, Any], output_path: Path) -> dict[str, Any]:
        clips = timeline.get("clips", [])
        assets_by_id = {asset["id"]: asset for asset in timeline.get("assets", [])}
        if not clips:
            return {"status": "failed", "output": None, "log": "Timeline has no clips."}

        output_path.parent.mkdir(parents=True, exist_ok=True)
        export = timeline.get("export", {})
        width = int(export.get("width", 1080))
        height = int(export.get("height", 1920))
        fps = int(export.get("fps", 30))

        commands_log: list[str] = []
        try:
            with tempfile.TemporaryDirectory(prefix="agent_video_render_") as temp_dir_raw:
                temp_dir = Path(temp_dir_raw)
                segment_paths = self._render_segments(clips, assets_by_id, temp_dir, width, height, fps, commands_log)
                if not segment_paths:
                    return {"status": "failed", "output": None, "log": "No renderable visual clips found."}

                concat_output = temp_dir / "concat.mp4"
                concat_file = self._write_concat_file(segment_paths, temp_dir / "concat.txt")
                self._run(
                    [
                        settings.ffmpeg_path,
                        "-y",
                        "-f",
                        "concat",
                        "-safe",
                        "0",
                        "-i",
                        str(concat_file),
                        "-c",
                        "copy",
                        str(concat_output),
                    ],
                    commands_log,
                )

                subtitle_file = self._write_ass_subtitles(timeline.get("captions", []), temp_dir / "captions.ass", width, height)
                if subtitle_file:
                    subtitle_filter = f"ass='{self._escape_filter_path(subtitle_file)}'"
                    self._run(
                        [
                            settings.ffmpeg_path,
                            "-y",
                            "-i",
                            str(concat_output),
                            "-vf",
                            subtitle_filter,
                            "-c:v",
                            "libx264",
                            "-pix_fmt",
                            "yuv420p",
                            "-c:a",
                            "aac",
                            str(output_path),
                        ],
                        commands_log,
                    )
                else:
                    output_path.write_bytes(concat_output.read_bytes())

            return {"status": "success", "output": str(output_path), "log": "\n\n".join(commands_log)}
        except FileNotFoundError:
            return {"status": "failed", "output": None, "log": f"ffmpeg not found: {settings.ffmpeg_path}"}
        except subprocess.CalledProcessError as exc:
            commands_log.append(self._format_log(exc.cmd if isinstance(exc.cmd, list) else [str(exc.cmd)], exc.stdout or "", exc.stderr or ""))
            return {"status": "failed", "output": None, "log": "\n\n".join(commands_log)}

    def _render_segments(
        self,
        clips: list[dict[str, Any]],
        assets_by_id: dict[str, dict[str, Any]],
        temp_dir: Path,
        width: int,
        height: int,
        fps: int,
        commands_log: list[str],
    ) -> list[Path]:
        segment_paths = []
        for index, clip in enumerate(clips):
            asset = assets_by_id.get(clip["assetId"])
            if not asset or asset.get("type") not in {"video", "image"}:
                continue
            output = temp_dir / f"segment_{index:04d}.mp4"
            duration = str(clip.get("duration", 5))
            trim_start = str(clip.get("trimStart", 0))
            video_filter = (
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,"
                f"fps={fps},format=yuv420p"
            )
            command = [settings.ffmpeg_path, "-y"]
            if asset.get("type") == "image":
                command.extend(["-loop", "1", "-t", duration, "-i", asset["path"]])
            else:
                command.extend(["-ss", trim_start, "-t", duration, "-i", asset["path"]])
            command.extend(
                [
                    "-vf",
                    video_filter,
                    "-an",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-pix_fmt",
                    "yuv420p",
                    str(output),
                ]
            )
            self._run(command, commands_log)
            segment_paths.append(output)
        return segment_paths

    def _write_concat_file(self, segment_paths: list[Path], output: Path) -> Path:
        lines = [f"file '{str(path).replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for path in segment_paths]
        output.write_text("\n".join(lines), encoding="utf-8")
        return output

    def _write_ass_subtitles(self, captions: list[dict[str, Any]], output: Path, width: int, height: int) -> Path | None:
        if not captions:
            return None
        events = []
        for caption in captions:
            start = float(caption.get("start", 0))
            end = start + float(caption.get("duration", 0))
            text = self._escape_ass_text(str(caption.get("text", "")))
            if text:
                events.append(f"Dialogue: 0,{self._ass_time(start)},{self._ass_time(end)},Default,,0,0,0,,{text}")
        if not events:
            return None
        content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Microsoft YaHei,42,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,1,2,60,60,90,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
{chr(10).join(events)}
"""
        output.write_text(content, encoding="utf-8-sig")
        return output

    def _run(self, command: list[str], commands_log: list[str]) -> None:
        completed = subprocess.run(command, capture_output=True, text=True, check=True)
        commands_log.append(self._format_log(command, completed.stdout, completed.stderr))

    def _ass_time(self, seconds: float) -> str:
        centiseconds = int(round(seconds * 100))
        hours, remainder = divmod(centiseconds, 360000)
        minutes, remainder = divmod(remainder, 6000)
        secs, centis = divmod(remainder, 100)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"

    def _escape_ass_text(self, text: str) -> str:
        return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}").replace("\n", "\\N")

    def _escape_filter_path(self, path: Path) -> str:
        escaped = str(path).replace("\\", "/").replace(":", "\\:")
        return escaped.replace("'", "\\'")

    def _format_log(self, command: list[str], stdout: str, stderr: str) -> str:
        quoted = " ".join(shlex.quote(part) for part in command)
        return f"$ {quoted}\n\nSTDOUT:\n{stdout}\n\nSTDERR:\n{stderr}"
