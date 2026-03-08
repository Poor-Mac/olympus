"""Banner image loading and caching utility."""

from typing import Optional
import os
import pygame
from calico.constants import TEAM_COLORS

# Cache: {(team_id, height): pygame.Surface}
_banner_cache = {}

_ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")


def get_banner(team_id: str, height: int) -> Optional[pygame.Surface]:
    """Get a team banner scaled to the given height, cached for reuse.

    Returns None if the banner file is missing.
    """
    key = (team_id, height)
    if key in _banner_cache:
        return _banner_cache[key]

    info = TEAM_COLORS.get(team_id)
    if info is None or "banner" not in info:
        _banner_cache[key] = None
        return None

    path = os.path.join(_ASSETS_DIR, info["banner"])
    try:
        raw = pygame.image.load(path).convert_alpha()
        scale = height / raw.get_height()
        width = int(raw.get_width() * scale)
        scaled = pygame.transform.smoothscale(raw, (width, height))
        _banner_cache[key] = scaled
        return scaled
    except (pygame.error, FileNotFoundError):
        _banner_cache[key] = None
        return None
