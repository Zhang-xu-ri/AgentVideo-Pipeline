from typing import Literal

from pydantic import BaseModel, Field


class ProjectInfo(BaseModel):
    id: str
    name: str
    fps: int = 30
    width: int = 1080
    height: int = 1920


class Asset(BaseModel):
    id: str
    path: str
    type: Literal["video", "audio", "image"]
    duration: float | None = None
    width: int | None = None
    height: int | None = None
    thumbnail: str | None = None


class Track(BaseModel):
    id: str
    type: Literal["video", "audio", "caption"]
    name: str


class Clip(BaseModel):
    id: str
    assetId: str
    trackId: str
    start: float
    duration: float
    trimStart: float = 0
    trimEnd: float | None = None


class Caption(BaseModel):
    id: str
    start: float
    duration: float
    text: str
    style: dict = Field(default_factory=dict)


class ExportSettings(BaseModel):
    format: Literal["mp4"] = "mp4"
    width: int = 1080
    height: int = 1920
    fps: int = 30


class Timeline(BaseModel):
    project: ProjectInfo
    assets: list[Asset]
    tracks: list[Track]
    clips: list[Clip]
    captions: list[Caption]
    export: ExportSettings = Field(default_factory=ExportSettings)

