"""Post-match results state — parchment theme with team banners."""

import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_UI_TEXT, COLOR_UI_ACCENT,
    COLOR_PARCHMENT_DARK, COLOR_DARK_WOOD,
    COLOR_GOLD_ACCENT,
)
from calico.rendering.hud import draw_heraldic_shield
from calico.rendering.banners import get_banner


class ResultsState(BaseState):
    """Show final score and winner after the match."""

    def __init__(self, game):
        super().__init__(game)
        self.team_a = None
        self.team_b = None
        self.selected = 0
        self.options = ["Play Again", "Main Menu"]
        self.font_title = None
        self.font_large = None
        self.font_medium = None
        self.font_option = None
        self.font_hint = None

    def enter(self, **kwargs):
        self.team_a = kwargs.get("team_a")
        self.team_b = kwargs.get("team_b")
        self.selected = 0

        # Record match result to history
        if self.team_a is not None and self.team_b is not None:
            sa, sb = self.team_a.score, self.team_b.score
            result = "W" if sa > sb else ("L" if sb > sa else "D")
            self.game.match_history.append({
                "player_team": self.team_a.team_id,
                "player_name": self.team_a.name,
                "opponent_team": self.team_b.team_id,
                "opponent_name": self.team_b.name,
                "player_score": sa,
                "opponent_score": sb,
                "result": result,
                "player_color": self.team_a.primary_color,
                "opponent_color": self.team_b.primary_color,
            })

        if self.font_title is None:
            self.font_title = pygame.font.Font(None, 64)
            self.font_large = pygame.font.Font(None, 80)
            self.font_medium = pygame.font.Font(None, 40)
            self.font_option = pygame.font.Font(None, 44)
            self.font_hint = pygame.font.Font(None, 24)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(self.options)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(self.options)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._select_option()
            elif event.key == pygame.K_ESCAPE:
                self.game.change_state("menu")

    def _select_option(self):
        if self.options[self.selected] == "Play Again":
            self.game.change_state("team_select")
        else:
            self.game.change_state("menu")

    def update(self, dt):
        pass

    def draw(self, screen):
        # Dark brown background
        screen.fill((30, 22, 14))

        if self.team_a is None or self.team_b is None:
            return

        cx = SCREEN_WIDTH // 2

        # Team banners on each side
        banner_height = 350
        banner_a = get_banner(self.team_a.team_id, banner_height)
        banner_b = get_banner(self.team_b.team_id, banner_height)

        if banner_a is not None:
            rect_a = banner_a.get_rect(midright=(cx - 280, 230))
            screen.blit(banner_a, rect_a)
        if banner_b is not None:
            rect_b = banner_b.get_rect(midleft=(cx + 280, 230))
            screen.blit(banner_b, rect_b)

        # Parchment content area (centered between banners)
        parch_w = 500
        parch_h = 320
        parch_x = cx - parch_w // 2
        parch_y = 50
        pygame.draw.rect(screen, COLOR_PARCHMENT_DARK,
                         (parch_x, parch_y, parch_w, parch_h), border_radius=8)
        pygame.draw.rect(screen, COLOR_DARK_WOOD,
                         (parch_x, parch_y, parch_w, parch_h), 3, border_radius=8)

        # Decorative gold borders
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (parch_x + 20, parch_y + 8),
                         (parch_x + parch_w - 20, parch_y + 8), 2)
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (parch_x + 20, parch_y + parch_h - 8),
                         (parch_x + parch_w - 20, parch_y + parch_h - 8), 2)

        # Title with shadow
        shadow = self.font_title.render("MATCH OVER", True, (40, 30, 20))
        screen.blit(shadow, shadow.get_rect(center=(cx + 2, parch_y + 42)))
        title = self.font_title.render("MATCH OVER", True, COLOR_GOLD_ACCENT)
        screen.blit(title, title.get_rect(center=(cx, parch_y + 40)))

        # Gold separator
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (cx - 100, parch_y + 70), (cx + 100, parch_y + 70), 1)

        # Determine winner
        score_a = self.team_a.score
        score_b = self.team_b.score
        if score_a > score_b:
            winner = self.team_a
            result_text = f"{self.team_a.name} wins!"
        elif score_b > score_a:
            winner = self.team_b
            result_text = f"{self.team_b.name} wins!"
        else:
            winner = None
            result_text = "It's a draw!"

        # Winner text with shadow
        winner_color = winner.primary_color if winner else COLOR_DARK_WOOD
        shadow = self.font_title.render(result_text, True, (40, 30, 20))
        screen.blit(shadow, shadow.get_rect(center=(cx + 1, parch_y + 101)))
        result = self.font_title.render(result_text, True, winner_color)
        screen.blit(result, result.get_rect(center=(cx, parch_y + 100)))

        # Gold separator under winner
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (cx - 80, parch_y + 130), (cx + 80, parch_y + 130), 1)

        # Score display
        score_y = parch_y + 200

        # Team A name + score
        team_a_x = cx - 120
        team_a_name = self.font_medium.render(self.team_a.name, True, self.team_a.primary_color)
        screen.blit(team_a_name, team_a_name.get_rect(center=(team_a_x, score_y - 25)))
        score_str_a = self._format_score(score_a)
        score_a_text = self.font_large.render(score_str_a, True, COLOR_DARK_WOOD)
        screen.blit(score_a_text, score_a_text.get_rect(center=(team_a_x, score_y + 25)))

        # VS
        vs_text = self.font_medium.render("VS", True, (120, 105, 85))
        screen.blit(vs_text, vs_text.get_rect(center=(cx, score_y + 5)))

        # Team B name + score
        team_b_x = cx + 120
        team_b_name = self.font_medium.render(self.team_b.name, True, self.team_b.primary_color)
        screen.blit(team_b_name, team_b_name.get_rect(center=(team_b_x, score_y - 25)))
        score_str_b = self._format_score(score_b)
        score_b_text = self.font_large.render(score_str_b, True, COLOR_DARK_WOOD)
        screen.blit(score_b_text, score_b_text.get_rect(center=(team_b_x, score_y + 25)))

        # Menu options below parchment
        options_y = parch_y + parch_h + 40
        for i, option in enumerate(self.options):
            y = options_y + i * 60
            is_selected = (i == self.selected)

            if is_selected:
                pill_w = 240
                pill_h = 44
                pill_rect = pygame.Rect(cx - pill_w // 2, y - pill_h // 2, pill_w, pill_h)
                pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, pill_rect, border_radius=6)
                pygame.draw.rect(screen, COLOR_GOLD_ACCENT, pill_rect, 2, border_radius=6)

            color = COLOR_DARK_WOOD if is_selected else COLOR_UI_TEXT
            text = self.font_option.render(option, True, color)
            text_rect = text.get_rect(center=(cx, y))
            screen.blit(text, text_rect)

            if is_selected:
                arrow = self.font_option.render(">", True, COLOR_GOLD_ACCENT)
                screen.blit(arrow, (text_rect.left - 40, text_rect.top))

        # Hint
        hint = self.font_hint.render(
            "W/S to navigate  |  Enter to select", True, (90, 80, 65)
        )
        hint_rect = hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40))
        screen.blit(hint, hint_rect)

    def _format_score(self, score):
        if score == int(score):
            return str(int(score))
        return f"{score:.1f}"
