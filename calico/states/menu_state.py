"""Main menu state — warm parchment theme."""

import os
import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_UI_TEXT, COLOR_UI_ACCENT, COLOR_SAND,
    COLOR_DARK_WOOD, COLOR_DARK_WOOD_LIGHT,
    COLOR_PARCHMENT_DARK, COLOR_GOLD_ACCENT,
)


class MenuState(BaseState):
    """Title screen with logo, Play and Quit options."""

    def __init__(self, game):
        super().__init__(game)
        self.selected = 0
        self.options = ["Play", "Tutorial", "Settings", "History", "Quit"]
        self.font_title = None
        self.font_subtitle = None
        self.font_option = None
        self.font_hint = None
        self.logo = None
        self.logo_rect = None

    def enter(self, **kwargs):
        self.selected = 0
        if self.font_title is None:
            self.font_title = pygame.font.Font(None, 72)
            self.font_subtitle = pygame.font.Font(None, 32)
            self.font_option = pygame.font.Font(None, 48)
            self.font_hint = pygame.font.Font(None, 24)
            self._load_logo()
        # Start menu music
        if self.game.sound:
            self.game.sound.play_music("music_menu")

    def _load_logo(self):
        """Load the logo image from assets, scaled to fit the menu."""
        logo_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "assets", "logo.png"
        )
        try:
            raw = pygame.image.load(logo_path).convert_alpha()
            target_h = 280
            scale = target_h / raw.get_height()
            target_w = int(raw.get_width() * scale)
            self.logo = pygame.transform.smoothscale(raw, (target_w, target_h))
            self.logo_rect = self.logo.get_rect(
                center=(SCREEN_WIDTH // 2, 180)
            )
        except (pygame.error, FileNotFoundError):
            self.logo = None

    def exit(self):
        """Stop menu music when leaving."""
        if self.game.sound:
            self.game.sound.stop_music()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP or event.key == pygame.K_w:
                self.selected = (self.selected - 1) % len(self.options)
            elif event.key == pygame.K_DOWN or event.key == pygame.K_s:
                self.selected = (self.selected + 1) % len(self.options)
            elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                self._select_option()
            elif event.key == pygame.K_ESCAPE:
                self.game.quit()

    def _select_option(self):
        if self.options[self.selected] == "Play":
            self.game.change_state("team_select")
        elif self.options[self.selected] == "Tutorial":
            self.game.change_state("tutorial")
        elif self.options[self.selected] == "Settings":
            self.game.change_state("settings")
        elif self.options[self.selected] == "History":
            self.game.change_state("match_history")
        elif self.options[self.selected] == "Quit":
            self.game.quit()

    def update(self, dt):
        pass

    def draw(self, screen):
        # Gradient background: dark brown top to slightly lighter bottom
        for y in range(SCREEN_HEIGHT):
            t = y / SCREEN_HEIGHT
            r = int(30 + t * 15)
            g = int(22 + t * 12)
            b = int(14 + t * 8)
            pygame.draw.line(screen, (r, g, b), (0, y), (SCREEN_WIDTH, y))

        if self.logo is not None:
            screen.blit(self.logo, self.logo_rect)
            options_start_y = self.logo_rect.bottom + 30
        else:
            # Fallback: text title with decorative lines
            cx = SCREEN_WIDTH // 2

            # Decorative line above title
            pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                             (cx - 180, 140), (cx + 180, 140), 2)

            # Title with shadow
            title_shadow = self.font_title.render("CALCIO STORICO", True, (20, 15, 10))
            screen.blit(title_shadow, title_shadow.get_rect(center=(cx + 2, 182)))
            title = self.font_title.render("CALCIO STORICO", True, COLOR_UI_ACCENT)
            screen.blit(title, title.get_rect(center=(cx, 180)))

            subtitle = self.font_subtitle.render("Fiorentino", True, COLOR_SAND)
            screen.blit(subtitle, subtitle.get_rect(center=(cx, 230)))

            # Decorative line below subtitle
            pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                             (cx - 120, 255), (cx + 120, 255), 1)

            desc = self.font_hint.render(
                "The brutal medieval football of Florence", True, (140, 130, 110)
            )
            screen.blit(desc, desc.get_rect(center=(cx, 280)))

            options_start_y = 380

        # Menu options with parchment pill behind selected
        for i, option in enumerate(self.options):
            y = options_start_y + i * 52
            is_selected = (i == self.selected)

            if is_selected:
                # Parchment pill background
                pill_w = 200
                pill_h = 44
                pill_rect = pygame.Rect(
                    SCREEN_WIDTH // 2 - pill_w // 2, y - pill_h // 2,
                    pill_w, pill_h
                )
                pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, pill_rect, border_radius=6)
                pygame.draw.rect(screen, COLOR_GOLD_ACCENT, pill_rect, 2, border_radius=6)

            color = COLOR_DARK_WOOD if is_selected else COLOR_UI_TEXT
            text = self.font_option.render(option, True, color)
            text_rect = text.get_rect(center=(SCREEN_WIDTH // 2, y))
            screen.blit(text, text_rect)

            if is_selected:
                arrow = self.font_option.render(">", True, COLOR_GOLD_ACCENT)
                screen.blit(arrow, (text_rect.left - 40, text_rect.top))

        # Controls hint
        hint = self.font_hint.render(
            "W/S or Up/Down to navigate  |  Enter to select", True, (90, 80, 65)
        )
        hint_rect = hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 40))
        screen.blit(hint, hint_rect)

        # Version
        ver = self.font_hint.render("v1.0.0-beta", True, (60, 50, 40))
        screen.blit(ver, (SCREEN_WIDTH - ver.get_width() - 12, SCREEN_HEIGHT - 28))
