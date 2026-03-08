"""HUD rendering — dark wood panels, parchment score area, team banners."""

import pygame
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, PITCH_Y,
    COLOR_UI_TEXT, COLOR_UI_ACCENT,
    COLOR_STAMINA_BG, COLOR_STAMINA_FILL, COLOR_STAMINA_LOW,
    COLOR_DARK_WOOD, COLOR_DARK_WOOD_LIGHT, COLOR_GOLD_ACCENT,
    COLOR_PARCHMENT_DARK,
    PLAYER_STAMINA_MAX, TEAM_COLORS,
)
from calico.rendering.banners import get_banner


def draw_heraldic_shield(screen, cx, cy, size, team_id):
    """Draw a pointed-bottom heraldic shield filled with team colors."""
    colors = TEAM_COLORS[team_id]
    primary = colors["primary"]
    secondary = colors["secondary"]
    accent = colors.get("crest_accent", COLOR_GOLD_ACCENT)

    w = size
    h = int(size * 1.3)

    shield_points = [
        (cx - w, cy - h // 2),
        (cx + w, cy - h // 2),
        (cx + w, cy + h // 4),
        (cx, cy + h // 2),
        (cx - w, cy + h // 4),
    ]
    pygame.draw.polygon(screen, primary, shield_points)
    pygame.draw.polygon(screen, secondary, shield_points, 2)

    # Inner accent dot
    pygame.draw.circle(screen, accent, (cx, cy), max(2, size // 4))


class HUD:
    """Heads-up display with dark wood panels and parchment accents."""

    def __init__(self):
        self.font_large = None
        self.font_medium = None
        self.font_small = None
        self._initialized = False

    def init_fonts(self):
        """Initialize fonts (must be called after pygame.init)."""
        if self._initialized:
            return
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 22)
        self._initialized = True

    def draw(self, screen, team_a, team_b, match_timer, controlled_player=None):
        """Draw the full HUD."""
        self.init_fonts()
        self._draw_top_bar(screen, team_a, team_b, match_timer)
        self._draw_bottom_bar(screen, controlled_player)

    def _draw_top_bar(self, screen, team_a, team_b, match_timer):
        """Draw the top HUD bar with dark wood texture."""
        bar_height = PITCH_Y - 5

        # Dark wood background
        pygame.draw.rect(screen, COLOR_DARK_WOOD, (0, 0, SCREEN_WIDTH, bar_height))

        # Wood grain lines
        for gy in range(2, bar_height - 1, 4):
            pygame.draw.line(screen, COLOR_DARK_WOOD_LIGHT,
                             (0, gy), (SCREEN_WIDTH, gy), 1)

        # Gold accent separator at bottom
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (0, bar_height - 2), (SCREEN_WIDTH, bar_height - 2), 2)

        # Parchment center rectangle for timer/VS
        parch_w = 200
        parch_h = bar_height - 12
        parch_x = SCREEN_WIDTH // 2 - parch_w // 2
        parch_y = 4
        pygame.draw.rect(screen, COLOR_PARCHMENT_DARK,
                         (parch_x, parch_y, parch_w, parch_h), border_radius=4)
        pygame.draw.rect(screen, COLOR_DARK_WOOD,
                         (parch_x, parch_y, parch_w, parch_h), 2, border_radius=4)

        # Decorative lines flanking the parchment
        flank_y = bar_height // 2
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (parch_x - 60, flank_y), (parch_x - 5, flank_y), 1)
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (parch_x + parch_w + 5, flank_y),
                         (parch_x + parch_w + 60, flank_y), 1)

        # Team scores and names
        self._draw_team_score(screen, team_a, bar_height, is_left=True)
        self._draw_team_score(screen, team_b, bar_height, is_left=False)

        # VS text on parchment
        vs_text = self.font_medium.render("VS", True, COLOR_DARK_WOOD)
        vs_rect = vs_text.get_rect(center=(SCREEN_WIDTH // 2, bar_height // 2 - 8))
        screen.blit(vs_text, vs_rect)

        # Match timer on parchment
        remaining = max(0, match_timer)
        minutes = int(remaining) // 60
        seconds = int(remaining) % 60
        timer_str = f"{minutes}:{seconds:02d}"
        timer_text = self.font_medium.render(timer_str, True, COLOR_DARK_WOOD)
        timer_rect = timer_text.get_rect(center=(SCREEN_WIDTH // 2, bar_height // 2 + 14))
        screen.blit(timer_text, timer_rect)

    def _draw_team_score(self, screen, team, bar_height, is_left):
        """Draw team name, crest, and score on one side."""
        if is_left:
            name_x = SCREEN_WIDTH // 4
            score_x = SCREEN_WIDTH // 2 - 80
            crest_x = name_x - 85
        else:
            name_x = 3 * SCREEN_WIDTH // 4
            score_x = SCREEN_WIDTH // 2 + 80
            crest_x = name_x + 85

        # Team banner (small) or fallback heraldic shield
        mini_banner = get_banner(team.team_id, 60)
        if mini_banner is not None:
            banner_rect = mini_banner.get_rect(center=(crest_x, bar_height // 2))
            screen.blit(mini_banner, banner_rect)
        else:
            draw_heraldic_shield(screen, crest_x, bar_height // 2, 12, team.team_id)

        # Team name
        name_text = self.font_medium.render(team.name, True, team.primary_color)
        name_rect = name_text.get_rect(center=(name_x, bar_height // 2 - 10))
        screen.blit(name_text, name_rect)

        # Quarter name
        quarter_text = self.font_small.render(team.quarter, True, (160, 145, 120))
        quarter_rect = quarter_text.get_rect(center=(name_x, bar_height // 2 + 12))
        screen.blit(quarter_text, quarter_rect)

        # Score
        score_str = self._format_score(team.score)
        score_text = self.font_large.render(score_str, True, COLOR_UI_TEXT)
        score_rect = score_text.get_rect(center=(score_x, bar_height // 2))
        screen.blit(score_text, score_rect)

    def _format_score(self, score):
        """Format score, showing half points."""
        if score == int(score):
            return str(int(score))
        return f"{score:.1f}"

    def _draw_bottom_bar(self, screen, controlled_player):
        """Draw stamina bar and controls hint with dark wood theme."""
        bar_y = SCREEN_HEIGHT - 50
        bar_height = 45

        # Dark wood background
        pygame.draw.rect(screen, COLOR_DARK_WOOD, (0, bar_y, SCREEN_WIDTH, bar_height))

        # Wood grain
        for gy in range(bar_y + 2, bar_y + bar_height - 1, 4):
            pygame.draw.line(screen, COLOR_DARK_WOOD_LIGHT,
                             (0, gy), (SCREEN_WIDTH, gy), 1)

        # Gold accent top edge
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (0, bar_y), (SCREEN_WIDTH, bar_y), 2)

        # Stamina bar
        if controlled_player is not None:
            self._draw_stamina_bar(screen, controlled_player, bar_y)

        # Controls hint (warmer gray)
        controls = "WASD:Move  Shift:Sprint  J:Pass  K:Shoot  L:Punch  ;:Tackle  Space:Switch"
        hint_text = self.font_small.render(controls, True, (140, 130, 110))
        hint_rect = hint_text.get_rect(center=(SCREEN_WIDTH // 2, bar_y + 32))
        screen.blit(hint_text, hint_rect)

    def _draw_stamina_bar(self, screen, player, bar_y):
        """Draw beveled stamina bar."""
        label = self.font_small.render("Stamina", True, COLOR_UI_TEXT)
        screen.blit(label, (20, bar_y + 5))

        bar_x = 90
        bar_w = 150
        bar_h = 14
        bar_rect = (bar_x, bar_y + 6, bar_w, bar_h)

        # Background
        pygame.draw.rect(screen, COLOR_STAMINA_BG, bar_rect)

        # Fill
        fill_frac = player.stamina / PLAYER_STAMINA_MAX
        fill_color = COLOR_STAMINA_FILL if fill_frac > 0.3 else COLOR_STAMINA_LOW
        fill_w = int(bar_w * fill_frac)
        if fill_w > 0:
            pygame.draw.rect(screen, fill_color, (bar_x, bar_y + 6, fill_w, bar_h))

        # Bevel effect
        pygame.draw.line(screen, (100, 100, 100),
                         (bar_x, bar_y + 6), (bar_x + bar_w, bar_y + 6), 1)
        pygame.draw.line(screen, (100, 100, 100),
                         (bar_x, bar_y + 6), (bar_x, bar_y + 6 + bar_h), 1)
        pygame.draw.line(screen, (30, 30, 30),
                         (bar_x, bar_y + 6 + bar_h), (bar_x + bar_w, bar_y + 6 + bar_h), 1)
        pygame.draw.line(screen, (30, 30, 30),
                         (bar_x + bar_w, bar_y + 6), (bar_x + bar_w, bar_y + 6 + bar_h), 1)

        # Outer border
        pygame.draw.rect(screen, COLOR_UI_TEXT, bar_rect, 1)
