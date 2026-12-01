"""Versioned data and renderer boundary shared by all concept families."""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from PIL import Image

Point = tuple[float, float]

@dataclass(frozen=True)
class Shape:
    kind: str
    points: tuple[Point, ...]
    color: str
    width: float = 1

@dataclass(frozen=True)
class Layer:
    id: str
    functional: bool
    shapes: tuple[Shape, ...] = ()
    raster: Path | None = None
    center: Point = (24, 24)
    scale: float = 1
    rotation: float = 0
    offset: Point = (0, 0)
    opacity: float = 1
    protect_functional: bool = True

@dataclass(frozen=True)
class Scene:
    layers: tuple[Layer, ...]
    anchor: Point
    scale: float

class Renderer(Protocol):
    def render(self, scene: Scene) -> tuple[Image.Image, Image.Image, tuple[int, int]]:
        """Return canonical RGBA, functional alpha mask and integer hotspot."""

