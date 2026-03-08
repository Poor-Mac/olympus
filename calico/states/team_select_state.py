"""Team selection state — parchment cards with team banner images."""

import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, TEAM_COLORS, TEAM_IDS, TEAM_MODIFIERS,
    COLOR_UI_TEXT, COLOR_UI_ACCENT,
    COLOR_PARCHMENT_DARK, COLOR_DARK_WOOD, COLOR_DARK_WOOD_LIGHT,
    COLOR_GOLD_ACCENT, COLOR_GOLD_DARK,
)
from calico.rendering.hud import draw_heraldic_shield
from calico.rendering.banners import get_banner


class TeamSelectState(BaseState):
    """Pick your team from the 4 Florentine quarters."""

    def __init__(self, game):
        super().__init__(game)
        self.selected = 0
        self.teams = TEAM_IDS
        self.phase = "player"       # "player" or "opponent"
        self.player_team_index = 0  # locked in when player confirms
        self.opponent_indices = []  # team indices available as opponents
        self.font_title = None
        self.font_team = None
        self.font_quarter = None
        self.font_hint = None
        self.font_stat = None

    def enter(self, **kwargs):
        self.selected = 0
        self.phase = "player"
        self.player_team_index = 0
        self.opponent_indices = []
        if self.font_title is None:
            self.font_title = pygame.font.Font(None, 56)
            self.font_team = pygame.font.Font(None, 44)
            self.font_quarter = pygame.font.Font(None, 28)
            self.font_hint = pygame.font.Font(None, 24)
            self.font_stat = pygame.font.Font(None, 20)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        if self.phase == "player":
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.selected = (self.selected - 1) % len(self.teams)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.selected = (self.selected + 1) % len(self.teams)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._confirm_player_team()
            elif event.key == pygame.K_ESCAPE:
                self.game.change_state("menu")

        elif self.phase == "opponent":
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.selected = (self.selected - 1) % len(self.opponent_indices)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.selected = (self.selected + 1) % len(self.opponent_indices)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._confirm_opponent_team()
            elif event.key == pygame.K_ESCAPE:
                # Go back to player selection
                self.phase = "player"
                self.selected = self.player_team_index

    def _confirm_player_team(self):
        """Lock in the player's team and move to opponent selection."""
        self.player_team_index = self.selected
        self.opponent_indices = [i for i in range(len(self.teams)) if i != self.player_team_index]
        self.selected = 0
        self.phase = "opponent"

    def _confirm_opponent_team(self):
        """Start the match with the chosen opponent."""
        player_team = self.teams[self.player_team_index]
        opponent_team = self.teams[self.opponent_indices[self.selected]]
        self.game.change_state(
            "match",
            player_team_id=player_team,
            opponent_team_id=opponent_team,
        )

    def update(self, dt):
        pass

    def draw(self, screen):
        # Dark brown background
        screen.fill((30, 22, 14))

        # Title with shadow — changes per phase
        cx = SCREEN_WIDTH // 2
        title_text = "CHOOSE YOUR TEAM" if self.phase == "player" else "CHOOSE YOUR OPPONENT"
        shadow = self.font_title.render(title_text, True, (20, 15, 10))
        screen.blit(shadow, shadow.get_rect(center=(cx + 2, 82)))
        title = self.font_title.render(title_text, True, COLOR_GOLD_ACCENT)
        screen.blit(title, title.get_rect(center=(cx, 80)))

        # Decorative line under title
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (cx - 200, 110), (cx + 200, 110), 2)

        # Team cards
        card_width = 220
        card_height = 460
        total_width = len(self.teams) * card_width + (len(self.teams) - 1) * 30
        start_x = (SCREEN_WIDTH - total_width) // 2

        for i, team_id in enumerate(self.teams):
            info = TEAM_COLORS[team_id]
            x = start_x + i * (card_width + 30)
            y = 130

            # Determine card visual state
            if self.phase == "player":
                card_state = "selected" if i == self.selected else "unselected"
            else:
                # Opponent phase
                if i == self.player_team_index:
                    card_state = "locked"
                elif i == self.opponent_indices[self.selected]:
                    card_state = "selected"
                else:
                    card_state = "unselected"

            self._draw_team_card(screen, x, y, card_width, card_height,
                                 info, team_id, card_state)

        # Controls hint — changes per phase
        if self.phase == "player":
            hint_text = "A/D or Left/Right to choose  |  Enter to select  |  Esc to go back"
        else:
            hint_text = "A/D or Left/Right to choose  |  Enter to select  |  Esc to go back"
        hint = self.font_hint.render(hint_text, True, (90, 80, 65))
        hint_rect = hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 20))
        screen.blit(hint, hint_rect)

    def _draw_team_card(self, screen, x, y, w, h, info, team_id, card_state):
        """Draw a single team selection card.

        card_state: "selected" (cursor), "locked" (player's team in phase 2), "unselected"
        """
        primary = info["primary"]
        is_highlighted = card_state in ("selected", "locked")

        # Card background — parchment tone when highlighted, dark when not
        card_color = COLOR_PARCHMENT_DARK if is_highlighted else (45, 35, 25)
        pygame.draw.rect(screen, card_color, (x, y, w, h), border_radius=10)

        # Border style depends on card state
        if card_state == "selected":
            pygame.draw.rect(screen, COLOR_GOLD_ACCENT, (x, y, w, h), 3, border_radius=10)
            # Subtle glow effect
            glow_rect = pygame.Rect(x - 3, y - 3, w + 6, h + 6)
            glow_surf = pygame.Surface((glow_rect.width, glow_rect.height))
            glow_surf.fill(COLOR_GOLD_ACCENT)
            glow_surf.set_alpha(40)
            screen.blit(glow_surf, glow_rect.topleft)
            # Redraw card on top of glow
            pygame.draw.rect(screen, card_color, (x, y, w, h), border_radius=10)
            pygame.draw.rect(screen, COLOR_GOLD_ACCENT, (x, y, w, h), 3, border_radius=10)
        elif card_state == "locked":
            pygame.draw.rect(screen, primary, (x, y, w, h), 3, border_radius=10)
        else:
            pygame.draw.rect(screen, COLOR_DARK_WOOD, (x, y, w, h), 2, border_radius=10)

        # Banner image — fills most of the card
        banner_height = 280
        banner = get_banner(team_id, banner_height)
        if banner is not None:
            banner_rect = banner.get_rect(center=(x + w // 2, y + 20 + banner_height // 2))
            screen.blit(banner, banner_rect)
        else:
            # Fallback: heraldic shield if banner missing
            draw_heraldic_shield(screen, x + w // 2, y + 120, 30, team_id)

        # Team name below banner
        text_base = y + banner_height + 50
        text_color = COLOR_DARK_WOOD if is_highlighted else primary
        name_text = self.font_team.render(info["name"], True, text_color)
        name_rect = name_text.get_rect(center=(x + w // 2, text_base))
        screen.blit(name_text, name_rect)

        # Quarter name
        quarter_color = (120, 105, 85) if is_highlighted else (150, 150, 150)
        quarter_text = self.font_quarter.render(info["quarter"], True, quarter_color)
        quarter_rect = quarter_text.get_rect(center=(x + w // 2, text_base + 30))
        screen.blit(quarter_text, quarter_rect)

        # Playstyle label + stat bars
        mods = TEAM_MODIFIERS.get(team_id, {})
        label = mods.get("label", "")
        label_color = COLOR_GOLD_ACCENT if is_highlighted else COLOR_GOLD_DARK
        label_text = self.font_stat.render(label, True, label_color)
        label_rect = label_text.get_rect(center=(x + w // 2, text_base + 55))
        screen.blit(label_text, label_rect)

        # Stat bars
        bar_x = x + 40
        bar_w = 100
        bar_h = 8
        stat_names = [("Speed", mods.get("speed", 1.0)),
                      ("Strength", mods.get("strength", 1.0)),
                      ("Stamina", mods.get("stamina", 1.0))]
        for si, (stat_label, stat_val) in enumerate(stat_names):
            bar_y = text_base + 72 + si * 18
            # Label
            stat_label_color = (100, 90, 75) if is_highlighted else (130, 130, 130)
            sl_text = self.font_stat.render(stat_label, True, stat_label_color)
            screen.blit(sl_text, (bar_x - 2, bar_y - 10))
            # Background bar
            bg_rect = pygame.Rect(bar_x + 60, bar_y - 6, bar_w, bar_h)
            pygame.draw.rect(screen, (30, 25, 18), bg_rect, border_radius=3)
            # Filled portion: map 0.85-1.15 → 0-100% of bar width
            fill_frac = max(0.0, min(1.0, (stat_val - 0.85) / 0.30))
            fill_w = int(bar_w * fill_frac)
            if fill_w > 0:
                fill_rect = pygame.Rect(bar_x + 60, bar_y - 6, fill_w, bar_h)
                pygame.draw.rect(screen, primary, fill_rect, border_radius=3)

        # Badge at bottom of card
        if card_state == "selected":
            sel_text = self.font_stat.render("< SELECTED >", True, COLOR_GOLD_ACCENT)
            sel_rect = sel_text.get_rect(center=(x + w // 2, text_base + 118))
            screen.blit(sel_text, sel_rect)
        elif card_state == "locked":
            lock_text = self.font_stat.render("YOUR TEAM", True, primary)
            lock_rect = lock_text.get_rect(center=(x + w // 2, text_base + 118))
            screen.blit(lock_text, lock_rect)
