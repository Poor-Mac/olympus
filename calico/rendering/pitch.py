"""Pitch rendering — textured sand field, wooden fences, aged chalk, rope nets.

The pitch is pre-rendered to a cached surface on first call for performance.
"""

import pygame
import random
import math
from calico.constants import (
    PITCH_RECT, PITCH_X, PITCH_Y, PITCH_WIDTH, PITCH_HEIGHT,
    PITCH_CENTER_X, PITCH_CENTER_Y,
    GOAL_LEFT_RECT, GOAL_RIGHT_RECT, GOAL_DEPTH, GOAL_HEIGHT, GOAL_Y,
    COLOR_SAND, COLOR_SAND_DARK, COLOR_SAND_LIGHT,
    COLOR_DARK_WOOD, COLOR_DARK_WOOD_LIGHT,
    COLOR_AGED_CHALK, COLOR_AGED_CHALK_ALPHA,
    COLOR_ROPE, COLOR_GOLD_ACCENT,
    PITCH_FENCE_WIDTH,
    SCREEN_WIDTH, SCREEN_HEIGHT,
)

# Module-level cache
_cached_pitch = None


def draw_pitch(screen: pygame.Surface):
    """Draw the full pitch from the cached surface."""
    global _cached_pitch
    if _cached_pitch is None:
        _cached_pitch = _build_pitch_surface()
    screen.blit(_cached_pitch, (0, 0))


def invalidate_pitch_cache():
    """Force re-render of the cached pitch (e.g., on window resize)."""
    global _cached_pitch
    _cached_pitch = None


def _build_pitch_surface() -> pygame.Surface:
    """Pre-render the entire pitch to an off-screen surface."""
    surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)).convert()

    # Dark background around the pitch
    surf.fill((35, 28, 18))

    # --- Sand field ---
    _draw_sand_texture(surf)

    # --- Wooden plank fences ---
    _draw_wooden_fences(surf)

    # --- Center markings (aged chalk) ---
    _draw_center_markings(surf)

    # --- Goals ---
    _draw_goal(surf, GOAL_LEFT_RECT, is_left=True)
    _draw_goal(surf, GOAL_RIGHT_RECT, is_left=False)

    # --- Corner lily decorations ---
    _draw_corner_lilies(surf)

    # --- Vignette ---
    _draw_vignette(surf)

    return surf


def _draw_sand_texture(surf: pygame.Surface):
    """Draw the sand pitch with noise texture and subtle stripes."""
    # Base sand fill
    pygame.draw.rect(surf, COLOR_SAND, PITCH_RECT)

    # Subtle alternating stripe bands (softer than before)
    stripe_surf = pygame.Surface((PITCH_WIDTH, PITCH_HEIGHT), pygame.SRCALPHA)
    for i in range(0, PITCH_WIDTH, 40):
        if (i // 40) % 2 == 0:
            pygame.draw.rect(stripe_surf, (255, 255, 255, 12), (i, 0, 40, PITCH_HEIGHT))
        else:
            pygame.draw.rect(stripe_surf, (0, 0, 0, 8), (i, 0, 40, PITCH_HEIGHT))
    surf.blit(stripe_surf, (PITCH_X, PITCH_Y))

    # Sand noise — scatter random dots for grain
    rng = random.Random(42)  # Fixed seed for consistent texture
    num_dots = 2500
    for _ in range(num_dots):
        x = rng.randint(PITCH_X, PITCH_X + PITCH_WIDTH - 1)
        y = rng.randint(PITCH_Y, PITCH_Y + PITCH_HEIGHT - 1)
        color = rng.choice([COLOR_SAND_DARK, COLOR_SAND_LIGHT,
                            (215, 190, 145), (228, 205, 165)])
        size = rng.randint(1, 2)
        if size == 1:
            surf.set_at((x, y), color)
        else:
            pygame.draw.circle(surf, color, (x, y), 1)


def _draw_wooden_fences(surf: pygame.Surface):
    """Draw thick wooden plank fences around the pitch."""
    fw = PITCH_FENCE_WIDTH

    # Fence rectangles (top, bottom, left, right)
    fence_rects = [
        (PITCH_X - fw, PITCH_Y - fw, PITCH_WIDTH + fw * 2, fw),          # top
        (PITCH_X - fw, PITCH_Y + PITCH_HEIGHT, PITCH_WIDTH + fw * 2, fw),  # bottom
        (PITCH_X - fw, PITCH_Y, fw, PITCH_HEIGHT),                         # left
        (PITCH_X + PITCH_WIDTH, PITCH_Y, fw, PITCH_HEIGHT),                # right
    ]

    for rect in fence_rects:
        # Dark wood base
        pygame.draw.rect(surf, COLOR_DARK_WOOD, rect)
        # Inner lighter highlight (wood grain)
        inner = (rect[0] + 1, rect[1] + 1, rect[2] - 2, rect[3] - 2)
        pygame.draw.rect(surf, COLOR_DARK_WOOD_LIGHT, inner, 1)

    # Wood grain lines on horizontal fences
    for rect in fence_rects[:2]:  # top and bottom
        for gy in range(rect[1] + 2, rect[1] + rect[3] - 1, 3):
            pygame.draw.line(surf, (65, 42, 25),
                             (rect[0] + 2, gy), (rect[0] + rect[2] - 2, gy), 1)

    # Wood grain lines on vertical fences
    for rect in fence_rects[2:]:  # left and right
        for gx in range(rect[0] + 2, rect[0] + rect[2] - 1, 3):
            pygame.draw.line(surf, (65, 42, 25),
                             (gx, rect[1] + 2), (gx, rect[1] + rect[3] - 2), 1)

    # Nail dots along the fences
    rng = random.Random(99)
    for rect in fence_rects:
        is_horizontal = rect[2] > rect[3]
        if is_horizontal:
            for nx in range(rect[0] + 15, rect[0] + rect[2] - 10, 60):
                ny = rect[1] + rect[3] // 2
                pygame.draw.circle(surf, (90, 65, 40), (nx, ny), 2)
                pygame.draw.circle(surf, (40, 25, 12), (nx, ny), 2, 1)
        else:
            for ny in range(rect[1] + 15, rect[1] + rect[3] - 10, 60):
                nx = rect[0] + rect[2] // 2
                pygame.draw.circle(surf, (90, 65, 40), (nx, ny), 2)
                pygame.draw.circle(surf, (40, 25, 12), (nx, ny), 2, 1)

    # Gold accent line just inside the fence (inner border of the pitch)
    pygame.draw.rect(surf, COLOR_GOLD_ACCENT,
                     (PITCH_X - 1, PITCH_Y - 1, PITCH_WIDTH + 2, PITCH_HEIGHT + 2), 1)


def _draw_center_markings(surf: pygame.Surface):
    """Draw aged chalk center line and circle."""
    chalk_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    chalk_color = (*COLOR_AGED_CHALK, COLOR_AGED_CHALK_ALPHA)

    # Center line
    pygame.draw.line(
        chalk_surf, chalk_color,
        (PITCH_CENTER_X, PITCH_Y + 8),
        (PITCH_CENTER_X, PITCH_Y + PITCH_HEIGHT - 8),
        3
    )

    # Center circle
    pygame.draw.circle(chalk_surf, chalk_color, (PITCH_CENTER_X, PITCH_CENTER_Y), 50, 3)

    # Center dot
    pygame.draw.circle(chalk_surf, chalk_color, (PITCH_CENTER_X, PITCH_CENTER_Y), 5)

    # Add chalk wear — scatter small transparent gaps
    rng = random.Random(77)
    for _ in range(40):
        wx = rng.randint(PITCH_CENTER_X - 55, PITCH_CENTER_X + 55)
        wy = rng.randint(PITCH_CENTER_Y - 55, PITCH_CENTER_Y + 55)
        pygame.draw.circle(chalk_surf, (0, 0, 0, 0), (wx, wy), rng.randint(2, 4))

    surf.blit(chalk_surf, (0, 0))


def _draw_goal(surf: pygame.Surface, goal_rect: pygame.Rect, is_left: bool):
    """Draw a goal with rope net and wooden posts."""
    # Deep dark interior
    pygame.draw.rect(surf, (35, 25, 15), goal_rect)

    # Rope net — diagonal cross-hatch pattern
    net_spacing = 10
    rope_color = COLOR_ROPE

    # Diagonal lines (top-left to bottom-right)
    for offset in range(-goal_rect.height, goal_rect.width + goal_rect.height, net_spacing):
        x1 = goal_rect.left + offset
        y1 = goal_rect.top
        x2 = goal_rect.left + offset - goal_rect.height
        y2 = goal_rect.bottom
        # Clip to goal rect
        pygame.draw.line(surf, rope_color,
                         (max(goal_rect.left, min(goal_rect.right, x1)),
                          max(goal_rect.top, min(goal_rect.bottom, y1))),
                         (max(goal_rect.left, min(goal_rect.right, x2)),
                          max(goal_rect.top, min(goal_rect.bottom, y2))),
                         1)

    # Diagonal lines (top-right to bottom-left)
    for offset in range(-goal_rect.height, goal_rect.width + goal_rect.height, net_spacing):
        x1 = goal_rect.left + offset
        y1 = goal_rect.top
        x2 = goal_rect.left + offset + goal_rect.height
        y2 = goal_rect.bottom
        pygame.draw.line(surf, rope_color,
                         (max(goal_rect.left, min(goal_rect.right, x1)),
                          max(goal_rect.top, min(goal_rect.bottom, y1))),
                         (max(goal_rect.left, min(goal_rect.right, x2)),
                          max(goal_rect.top, min(goal_rect.bottom, y2))),
                         1)

    # Wooden posts — thick dark wood
    post_width = 6
    if is_left:
        post_x = goal_rect.right - post_width // 2
    else:
        post_x = goal_rect.left - post_width // 2

    # Vertical post (opening side)
    pygame.draw.line(surf, COLOR_DARK_WOOD,
                     (post_x, goal_rect.top), (post_x, goal_rect.bottom), post_width)
    # Lighter highlight on post
    pygame.draw.line(surf, COLOR_DARK_WOOD_LIGHT,
                     (post_x - 1, goal_rect.top), (post_x - 1, goal_rect.bottom), 1)

    # Top crossbar
    pygame.draw.line(surf, COLOR_DARK_WOOD,
                     (goal_rect.left, goal_rect.top),
                     (goal_rect.right, goal_rect.top), post_width)
    pygame.draw.line(surf, COLOR_DARK_WOOD_LIGHT,
                     (goal_rect.left, goal_rect.top + 1),
                     (goal_rect.right, goal_rect.top + 1), 1)

    # Bottom crossbar
    pygame.draw.line(surf, COLOR_DARK_WOOD,
                     (goal_rect.left, goal_rect.bottom),
                     (goal_rect.right, goal_rect.bottom), post_width)
    pygame.draw.line(surf, COLOR_DARK_WOOD_LIGHT,
                     (goal_rect.left, goal_rect.bottom - 1),
                     (goal_rect.right, goal_rect.bottom - 1), 1)


def _draw_corner_lilies(surf: pygame.Surface):
    """Draw small Florentine lily motifs in each corner of the pitch."""
    chalk_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    chalk_color = (*COLOR_AGED_CHALK, COLOR_AGED_CHALK_ALPHA - 40)

    corners = [
        (PITCH_X + 20, PITCH_Y + 20),
        (PITCH_X + PITCH_WIDTH - 20, PITCH_Y + 20),
        (PITCH_X + 20, PITCH_Y + PITCH_HEIGHT - 20),
        (PITCH_X + PITCH_WIDTH - 20, PITCH_Y + PITCH_HEIGHT - 20),
    ]

    for cx, cy in corners:
        # Simple 3-petal lily (fleur-de-lis simplified)
        size = 8
        # Center petal (upward)
        points_center = [
            (cx, cy - size),
            (cx - 3, cy),
            (cx + 3, cy),
        ]
        pygame.draw.polygon(chalk_surf, chalk_color, points_center)

        # Left petal
        points_left = [
            (cx - size, cy - size // 2),
            (cx - 2, cy + 1),
            (cx - 2, cy - 2),
        ]
        pygame.draw.polygon(chalk_surf, chalk_color, points_left)

        # Right petal
        points_right = [
            (cx + size, cy - size // 2),
            (cx + 2, cy + 1),
            (cx + 2, cy - 2),
        ]
        pygame.draw.polygon(chalk_surf, chalk_color, points_right)

        # Small stem
        pygame.draw.line(chalk_surf, chalk_color, (cx, cy), (cx, cy + size // 2), 2)

    surf.blit(chalk_surf, (0, 0))


def _draw_vignette(surf: pygame.Surface):
    """Subtle darkening around the pitch edges."""
    vignette = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)

    # Top strip above pitch
    for i in range(PITCH_Y):
        alpha = int(60 * (1 - i / max(1, PITCH_Y)))
        pygame.draw.line(vignette, (0, 0, 0, alpha), (0, i), (SCREEN_WIDTH, i))

    # Bottom strip below pitch
    bottom_start = PITCH_Y + PITCH_HEIGHT
    bottom_range = SCREEN_HEIGHT - bottom_start
    for i in range(bottom_range):
        alpha = int(60 * (i / max(1, bottom_range)))
        pygame.draw.line(vignette, (0, 0, 0, alpha),
                         (0, bottom_start + i), (SCREEN_WIDTH, bottom_start + i))

    surf.blit(vignette, (0, 0))
