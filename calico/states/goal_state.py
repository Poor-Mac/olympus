"""Goal celebration state — CACCIA! interstitial with team banner."""

import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    GOAL_CELEBRATION_DURATION,
    COLOR_UI_TEXT, COLOR_UI_ACCENT,
    COLOR_PARCHMENT_DARK, COLOR_GOLD_ACCENT, COLOR_DARK_WOOD,
)
from calico.rendering.hud import draw_heraldic_shield
from calico.rendering.banners import get_banner


class GoalState(BaseState):
    """Brief celebration screen after a caccia (goal)."""

    def __init__(self, game):
        super().__init__(game)
        self.timer = 0.0
        self.scoring_event = None
        self.team_a = None
        self.team_b = None
        self.match_timer = 0.0
        self.player_team_id = None
        self.opponent_team_id = None
        self.font_big = None
        self.font_medium = None
        self.font_small = None

    def enter(self, **kwargs):
        self.scoring_event = kwargs.get("scoring_event")
        self.team_a = kwargs.get("team_a")
        self.team_b = kwargs.get("team_b")
        self.match_timer = kwargs.get("match_timer", 0)
        self.player_team_id = kwargs.get("player_team_id")
        self.opponent_team_id = kwargs.get("opponent_team_id")
        self.timer = GOAL_CELEBRATION_DURATION

        if self.font_big is None:
            self.font_big = pygame.font.Font(None, 96)
            self.font_medium = pygame.font.Font(None, 48)
            self.font_small = pygame.font.Font(None, 32)

        # Play goal celebration music
        if self.game.sound:
            self.game.sound.play_music("music_goal")

        # Reset players to formation positions
        if self.team_a is not None:
            self.team_a.reset_players()
        if self.team_b is not None:
            self.team_b.reset_players()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._return_to_match()

    def update(self, dt):
        self.timer -= dt
        if self.timer <= 0:
            self._return_to_match()

    def exit(self):
        """Stop celebration music when leaving."""
        if self.game.sound:
            self.game.sound.stop_music()

    def _return_to_match(self):
        """Go back to the match preserving teams and scores."""
        self.game.change_state(
            "match",
            team_a=self.team_a,
            team_b=self.team_b,
            match_timer=self.match_timer,
        )

    def draw(self, screen):
        # Warm dark brown background
        screen.fill((30, 22, 14))

        scoring_team = self.scoring_event["scoring_team"]
        team_color = scoring_team.primary_color
        cx = SCREEN_WIDTH // 2

        # Team banner on the left side
        banner = get_banner(scoring_team.team_id, 400)
        if banner is not None:
            banner_rect = banner.get_rect(midright=(cx - 180, SCREEN_HEIGHT // 2 - 20))
            screen.blit(banner, banner_rect)

        # Parchment content rectangle (shifted right to balance with banner)
        parch_w = 450
        parch_h = 350
        parch_x = cx - 60
        parch_y = 120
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

        # Text center within parchment
        tcx = parch_x + parch_w // 2

        # CACCIA! text with shadow
        cy = parch_y + 60
        shadow = self.font_big.render("CACCIA!", True, (40, 30, 20))
        screen.blit(shadow, shadow.get_rect(center=(tcx + 2, cy + 2)))
        caccia_text = self.font_big.render("CACCIA!", True, team_color)
        screen.blit(caccia_text, caccia_text.get_rect(center=(tcx, cy)))

        # Scoring team name with shadow
        cy = parch_y + 140
        team_str = f"{scoring_team.name} scores!"
        shadow = self.font_medium.render(team_str, True, (40, 30, 20))
        screen.blit(shadow, shadow.get_rect(center=(tcx + 1, cy + 1)))
        team_text = self.font_medium.render(team_str, True, COLOR_DARK_WOOD)
        screen.blit(team_text, team_text.get_rect(center=(tcx, cy)))

        # Gold separator
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (tcx - 100, parch_y + 175), (tcx + 100, parch_y + 175), 1)

        # Score display
        cy = parch_y + 210
        score_a = self._format_score(self.team_a.score)
        score_b = self._format_score(self.team_b.score)
        score_str = f"{self.team_a.name} {score_a}  -  {score_b} {self.team_b.name}"
        shadow = self.font_medium.render(score_str, True, (40, 30, 20))
        screen.blit(shadow, shadow.get_rect(center=(tcx + 1, cy + 1)))
        score_text = self.font_medium.render(score_str, True, COLOR_DARK_WOOD)
        screen.blit(score_text, score_text.get_rect(center=(tcx, cy)))

        # Time remaining
        cy = parch_y + 280
        remaining = max(0, self.match_timer)
        minutes = int(remaining) // 60
        seconds = int(remaining) % 60
        time_str = f"{minutes}:{seconds:02d} remaining"
        notice = self.font_small.render(time_str, True, (120, 105, 85))
        screen.blit(notice, notice.get_rect(center=(tcx, cy)))

        # Skip hint
        skip = self.font_small.render("Press Enter to continue", True, (90, 75, 55))
        skip_rect = skip.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50))
        screen.blit(skip, skip_rect)

    def _format_score(self, score):
        if score == int(score):
            return str(int(score))
        return f"{score:.1f}"
