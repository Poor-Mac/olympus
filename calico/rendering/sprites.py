"""Player and ball sprite drawing — polygon bodies with position-specific details."""

import pygame
import math
from calico.constants import (
    PLAYER_RADIUS, BALL_RADIUS, BALL_COLOR, BALL_OUTLINE_COLOR, BALL_GLOW_COLOR,
    TEAM_COLORS, COLOR_HIGHLIGHT, COLOR_STUN_STARS,
    POSITION_SHORT_NAMES, COLOR_GOLD_ACCENT,
)
from calico.entities.player import PlayerState

# Dedicated larger font for the "BALL" label — initialized lazily
_ball_label_font = None


def _get_ball_label_font():
    global _ball_label_font
    if _ball_label_font is None:
        _ball_label_font = pygame.font.Font(None, 28)
    return _ball_label_font


# --- Position-specific body parameters ---
_BODY_PARAMS = {
    "datore_indietro": {"shoulder_w": 10, "waist_w": 7, "torso_h": 14, "head_r": 6, "detail": "bar"},
    "datore_innanzi":  {"shoulder_w": 8,  "waist_w": 6, "torso_h": 13, "head_r": 5, "detail": "chevron"},
    "sconciatore":     {"shoulder_w": 10, "waist_w": 7, "torso_h": 14, "head_r": 5, "detail": "x_mark"},
    "corridore":       {"shoulder_w": 7,  "waist_w": 5, "torso_h": 12, "head_r": 5, "detail": "sash"},
}
_DEFAULT_BODY = {"shoulder_w": 8, "waist_w": 6, "torso_h": 13, "head_r": 5, "detail": None}


def draw_players(screen: pygame.Surface, players, controlled_player=None, font=None):
    """Draw all players with polygon bodies.

    Non-carrier players are drawn slightly dimmed so the carrier pops.
    The carrier is drawn last (on top).
    """
    carrier = None
    for player in players:
        if player.has_ball:
            carrier = player
            break
    carrier_exists = carrier is not None

    # Draw non-carriers (dimmed if someone has the ball)
    for player in players:
        if player.has_ball:
            continue
        _draw_single_player(screen, player, player == controlled_player, font,
                            is_carrier=False, carrier_exists=carrier_exists)
    # Draw carrier last (on top of everything)
    if carrier is not None:
        _draw_single_player(screen, carrier, carrier == controlled_player, font,
                            is_carrier=True, carrier_exists=True)


def _draw_single_player(screen: pygame.Surface, player, is_controlled: bool,
                         font=None, is_carrier=False, carrier_exists=False):
    """Draw a single player with polygon body."""
    colors = TEAM_COLORS[player.team_id]
    primary = colors["primary"]
    secondary = colors["secondary"]
    px, py = int(player.pos.x), int(player.pos.y)

    # Get body params based on position
    body = _BODY_PARAMS.get(player.position.value, _DEFAULT_BODY)
    sw = body["shoulder_w"]
    ww = body["waist_w"]
    th = body["torso_h"]
    hr = body["head_r"]

    # --- Dim non-carriers when someone has the ball ---
    if carrier_exists and not is_carrier:
        dim = 0.55
        primary = (int(primary[0] * dim), int(primary[1] * dim), int(primary[2] * dim))
        secondary = (int(secondary[0] * dim), int(secondary[1] * dim), int(secondary[2] * dim))

    # --- Ball carrier: unmissable visual indicator ---
    if is_carrier:
        t = pygame.time.get_ticks() / 300.0
        pulse = math.sin(t * 2 * math.pi)

        # Gold diamond underneath
        diamond_size = int(PLAYER_RADIUS + 18 + pulse * 3)
        diamond_points = [
            (px, py - diamond_size),
            (px + diamond_size, py),
            (px, py + diamond_size),
            (px - diamond_size, py),
        ]
        pygame.draw.polygon(screen, (255, 220, 0), diamond_points)
        pygame.draw.polygon(screen, (180, 130, 0), diamond_points, 3)

        # Dark contrast ring
        pygame.draw.circle(screen, (40, 30, 0), (px, py), PLAYER_RADIUS + 6, 3)

        # Bouncing red arrow above
        bounce = abs(pulse) * 8
        arrow_tip_y = py - th - hr * 2 - 18 - int(bounce)
        arrow_w = 14
        arrow_h = 16
        arrow_points = [
            (px, arrow_tip_y + arrow_h),
            (px - arrow_w, arrow_tip_y),
            (px - arrow_w // 3, arrow_tip_y),
            (px - arrow_w // 3, arrow_tip_y - 8),
            (px + arrow_w // 3, arrow_tip_y - 8),
            (px + arrow_w // 3, arrow_tip_y),
            (px + arrow_w, arrow_tip_y),
        ]
        pygame.draw.polygon(screen, (255, 60, 0), arrow_points)
        pygame.draw.polygon(screen, (180, 30, 0), arrow_points, 2)

    # --- Controlled player highlight ---
    if is_controlled:
        ring_color = (255, 255, 255) if is_carrier else COLOR_HIGHLIGHT
        ring_width = 3 if is_carrier else 2
        pygame.draw.circle(screen, ring_color, (px, py), PLAYER_RADIUS + 4, ring_width)

    # --- Draw the player body ---
    _draw_player_body(screen, px, py, player, primary, secondary, body)

    # --- Facing indicator: small triangular arm ---
    arm_len = PLAYER_RADIUS + 6
    arm_tip = player.pos + player.facing * arm_len
    arm_perp = pygame.math.Vector2(-player.facing.y, player.facing.x) * 3
    arm_base1 = player.pos + player.facing * (PLAYER_RADIUS - 2) + arm_perp
    arm_base2 = player.pos + player.facing * (PLAYER_RADIUS - 2) - arm_perp
    arm_points = [
        (int(arm_tip.x), int(arm_tip.y)),
        (int(arm_base1.x), int(arm_base1.y)),
        (int(arm_base2.x), int(arm_base2.y)),
    ]
    pygame.draw.polygon(screen, secondary, arm_points)

    # --- Position label OR "BALL" label ---
    if is_carrier:
        ball_font = _get_ball_label_font()
        t = pygame.time.get_ticks() / 300.0
        bounce = abs(math.sin(t * 2 * math.pi)) * 8
        label_y = py - th - hr * 2 - 44 - int(bounce)
        label = ball_font.render("BALL", True, (255, 255, 255))
        label_rect = label.get_rect(center=(px, label_y))
        bg_rect = label_rect.inflate(12, 6)
        pygame.draw.rect(screen, (200, 50, 0), bg_rect, border_radius=5)
        pygame.draw.rect(screen, (255, 100, 50), bg_rect, 2, border_radius=5)
        screen.blit(label, label_rect)
    elif font is not None:
        short = POSITION_SHORT_NAMES.get(player.position.value, "")
        label_color = (150, 150, 150) if carrier_exists else (255, 255, 255)
        label = font.render(short, True, label_color)
        label_rect = label.get_rect(center=(px, py - th // 2 - hr - 8))
        screen.blit(label, label_rect)

    # --- Stunned indicator ---
    if player.state == PlayerState.STUNNED:
        _draw_stun_stars(screen, player)

    # --- Punch animation flash ---
    if player.punch_anim_timer.active:
        punch_pos = player.pos + player.facing * (PLAYER_RADIUS + 8)
        pygame.draw.circle(screen, (255, 200, 50), (int(punch_pos.x), int(punch_pos.y)), 6)

    # --- Tackle lunge indicator ---
    if player.tackle_lunge_timer.active:
        pygame.draw.circle(screen, (255, 100, 50), (px, py), PLAYER_RADIUS + 3, 3)

    # --- Ball drawn ON the carrier ---
    if is_carrier:
        ball_offset = player.facing * (PLAYER_RADIUS + 6)
        ball_pos = (int(player.pos.x + ball_offset.x), int(player.pos.y + ball_offset.y))
        pygame.draw.circle(screen, BALL_OUTLINE_COLOR, ball_pos, BALL_RADIUS + 2)
        pygame.draw.circle(screen, BALL_COLOR, ball_pos, BALL_RADIUS)
        pygame.draw.circle(screen, BALL_GLOW_COLOR, (ball_pos[0] - 2, ball_pos[1] - 2), 3)


def _draw_player_body(screen, px, py, player, primary, secondary, body):
    """Draw the trapezoid torso + circle head."""
    sw = body["shoulder_w"]
    ww = body["waist_w"]
    th = body["torso_h"]
    hr = body["head_r"]

    # Torso: trapezoid (wider at top = shoulders, narrower at bottom = waist)
    torso_top = py - th // 2 + hr // 2
    torso_bottom = py + th // 2
    torso_points = [
        (px - sw, torso_top),       # top-left (shoulder)
        (px + sw, torso_top),       # top-right (shoulder)
        (px + ww, torso_bottom),    # bottom-right (waist)
        (px - ww, torso_bottom),    # bottom-left (waist)
    ]
    pygame.draw.polygon(screen, primary, torso_points)
    pygame.draw.polygon(screen, secondary, torso_points, 2)

    # Head: circle above torso
    head_y = torso_top - hr + 1
    pygame.draw.circle(screen, primary, (px, head_y), hr)
    pygame.draw.circle(screen, secondary, (px, head_y), hr, 2)

    # Position-specific detail on torso
    detail = body["detail"]
    mid_y = (torso_top + torso_bottom) // 2

    if detail == "bar":
        # GK: horizontal bar across chest (armored look)
        pygame.draw.line(screen, secondary,
                         (px - sw + 3, mid_y - 1), (px + sw - 3, mid_y - 1), 2)
        pygame.draw.line(screen, secondary,
                         (px - sw + 3, mid_y + 2), (px + sw - 3, mid_y + 2), 2)

    elif detail == "chevron":
        # FB: chevron stripe
        ch_w = sw - 2
        ch_y = mid_y - 2
        pygame.draw.lines(screen, secondary, False, [
            (px - ch_w, ch_y), (px, ch_y + 4), (px + ch_w, ch_y)
        ], 2)

    elif detail == "x_mark":
        # HB (Sconciatore): X mark on chest
        xr = min(sw, 6)
        pygame.draw.line(screen, secondary,
                         (px - xr, mid_y - xr), (px + xr, mid_y + xr), 2)
        pygame.draw.line(screen, secondary,
                         (px + xr, mid_y - xr), (px - xr, mid_y + xr), 2)

    elif detail == "sash":
        # FW (Corridore): diagonal sash stripe
        sash_w = sw - 2
        pygame.draw.line(screen, secondary,
                         (px - sash_w, torso_top + 2),
                         (px + sash_w, torso_bottom - 2), 2)


def _draw_stun_stars(screen: pygame.Surface, player):
    """Draw spinning star indicators around a stunned player."""
    t = pygame.time.get_ticks() / 200.0
    num_stars = 3
    star_dist = PLAYER_RADIUS + 8
    for i in range(num_stars):
        angle = t + (i * 2 * math.pi / num_stars)
        sx = player.pos.x + math.cos(angle) * star_dist
        sy = player.pos.y + math.sin(angle) * star_dist
        size = 3
        points = [
            (sx, sy - size),
            (sx + size, sy),
            (sx, sy + size),
            (sx - size, sy),
        ]
        pygame.draw.polygon(screen, COLOR_STUN_STARS, points)


def draw_ball(screen: pygame.Surface, ball):
    """Draw the ball when it's loose or in flight."""
    if ball.carrier is not None:
        return

    pos = (int(ball.pos.x), int(ball.pos.y))

    # Pulsing glow ring — drawn directly (no SRCALPHA surface)
    t = pygame.time.get_ticks() / 250.0
    glow_size = int(BALL_RADIUS + 5 + 3 * math.sin(t * 2 * math.pi))
    pygame.draw.circle(screen, (230, 220, 130), pos, glow_size, 2)

    # Shadow
    shadow_pos = (pos[0] + 2, pos[1] + 3)
    pygame.draw.circle(screen, (120, 100, 60), shadow_pos, BALL_RADIUS)

    # Ball body
    pygame.draw.circle(screen, BALL_OUTLINE_COLOR, pos, BALL_RADIUS + 1)
    pygame.draw.circle(screen, BALL_COLOR, pos, BALL_RADIUS)
    pygame.draw.circle(screen, BALL_GLOW_COLOR, (pos[0] - 2, pos[1] - 2), 3)

    # Down-pointing arrow
    arrow_y = pos[1] - BALL_RADIUS - 14
    arrow_points = [
        (pos[0], pos[1] - BALL_RADIUS - 4),
        (pos[0] - 5, arrow_y),
        (pos[0] + 5, arrow_y),
    ]
    pygame.draw.polygon(screen, BALL_COLOR, arrow_points)
    pygame.draw.polygon(screen, BALL_OUTLINE_COLOR, arrow_points, 1)
