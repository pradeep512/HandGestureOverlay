"""config.toml loading. Every tunable in the app is reachable from here."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .frames import Handedness


@dataclass(frozen=True)
class ActiveRegion:
    """Sub-rectangle of the mirrored camera frame (normalized 0..1) that maps
    onto the target monitor."""

    left: float
    top: float
    right: float
    bottom: float


@dataclass(frozen=True)
class Config:
    camera_index: int
    cursor_hand: Handedness
    active_region: ActiveRegion
    one_euro_min_cutoff: float
    one_euro_beta: float


def load_config(path: Path) -> Config:
    with path.open("rb") as f:
        raw = tomllib.load(f)

    region = raw["cursor"]["active_region"]
    return Config(
        camera_index=raw["camera"]["index"],
        cursor_hand=Handedness(raw["hands"]["cursor_hand"]),
        active_region=ActiveRegion(
            left=region["left"],
            top=region["top"],
            right=region["right"],
            bottom=region["bottom"],
        ),
        one_euro_min_cutoff=raw["cursor"]["one_euro_min_cutoff"],
        one_euro_beta=raw["cursor"]["one_euro_beta"],
    )
