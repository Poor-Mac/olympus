"""Settings menu state — match duration, AI difficulty, controls reference."""

import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT, KEYS,
    COLOR_UI_TEXT, COLOR_UI_ACCENT,
    COLOR_PARCHMENT_DARK, COLOR_DARK_WOOD,
    COLOR_GOLD_ACCENT, COLOR_GOLD_DARK,
)


# Setting definitions
DURATION_OPTIONS = [
    (60, "1 min"),
    (180, "3 min"),
    (300, "5 min"),
]
DIFFICULTY_OPTIONS = ["easy", "normal", "hard"]
DIFFICULTY_LABELS = {"easy": "Easy", "normal": "Normal", "hard": "Hard"}

# Key display names
KEY_DISPLAY = {
    pygame.K_w: "W", pygame.K_s: "S", pygame.K_a: "A", pygame.K_d: "D",
    pygame.K_LSHIFT: "L-Shift", pygame.K_SPACE: "Space",
    pygame.K_j: "J", pygame.K_k: "K", pygame.K_l: "L",
    pygame.K_SEMICOLON: ";",
}

# Controls to show (label, key name from KEYS dict)
CONTROLS_LIST = [
    ("Move", "WASD"),
    ("Sprint", None),
    ("Pass", None),
    ("Shoot", None),
    ("Punch", None),
    ("Tackle", None),
    ("Switch Player", None),
]


class SettingsState(BaseState):
    """Settings menu — adjust match duration, AI difficulty, view controls."""

    # Selectable rows: 0=Duration, 1=Difficulty, 2=SFX Vol, 3=Music Vol, 4=Back
    NUM_SETTINGS = 5

    def __init__(self, game):
        super().__init__(game)
        self.selected = 0
        self.font_title = None
        self.font_setting = None
        self.font_value = None
        self.font_label = None
        self.font_hint = None

    def enter(self, **kwargs):
        self.selected = 0
        if self.font_title is None:
            self.font_title = pygame.font.Font(None, 56)
            self.font_setting = pygame.font.Font(None, 36)
            self.font_value = pygame.font.Font(None, 36)
            self.font_label = pygame.font.Font(None, 24)
            self.font_hint = pygame.font.Font(None, 22)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        if event.key in (pygame.K_UP, pygame.K_w):
            self.selected = (self.selected - 1) % self.NUM_SETTINGS
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            self.selected = (self.selected + 1) % self.NUM_SETTINGS
        elif event.key in (pygame.K_LEFT, pygame.K_a):
            self._adjust_setting(-1)
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            self._adjust_setting(1)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.selected == 4:  # Back
                self.game.change_state("menu")
        elif event.key == pygame.K_ESCAPE:
            self.game.change_state("menu")

    def _adjust_setting(self, direction):
        """Cycle a setting value left (-1) or right (+1)."""
        settings = self.game.settings

        if self.selected == 0:
            # Match Duration
            current_val = settings["match_duration"]
            current_idx = next(
                (i for i, (v, _) in enumerate(DURATION_OPTIONS) if v == current_val),
                1,  # default to 3 min
            )
            new_idx = (current_idx + direction) % len(DURATION_OPTIONS)
            settings["match_duration"] = DURATION_OPTIONS[new_idx][0]

        elif self.selected == 1:
            # AI Difficulty
            current_idx = DIFFICULTY_OPTIONS.index(settings["difficulty"])
            new_idx = (current_idx + direction) % len(DIFFICULTY_OPTIONS)
            settings["difficulty"] = DIFFICULTY_OPTIONS[new_idx]

        elif self.selected == 2:
            # SFX Volume (0-10)
            new_val = max(0, min(10, settings["sfx_volume"] + direction))
            settings["sfx_volume"] = new_val
            if self.game.sound:
                self.game.sound.set_sfx_volume(new_val / 10.0)

        elif self.selected == 3:
            # Music Volume (0-10)
            new_val = max(0, min(10, settings["music_volume"] + direction))
            settings["music_volume"] = new_val
            if self.game.sound:
                self.game.sound.set_music_volume(new_val / 10.0)

    def update(self, dt):
        pass

    def draw(self, screen):
        # Dark brown background
        screen.fill((30, 22, 14))

        cx = SCREEN_WIDTH // 2

        # Title
        shadow = self.font_title.render("SETTINGS", True, (20, 15, 10))
        screen.blit(shadow, shadow.get_rect(center=(cx + 2, 72)))
        title = self.font_title.render("SETTINGS", True, COLOR_GOLD_ACCENT)
        screen.blit(title, title.get_rect(center=(cx, 70)))

        # Decorative line
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (cx - 140, 100), (cx + 140, 100), 2)

        # --- Settings rows ---
        settings = self.game.settings
        row_y = 145

        # Row 0: Match Duration
        self._draw_setting_row(
            screen, row_y, "Match Duration",
            self._get_duration_label(settings["match_duration"]),
            is_selected=(self.selected == 0),
        )

        # Row 1: AI Difficulty
        row_y += 55
        self._draw_setting_row(
            screen, row_y, "AI Difficulty",
            DIFFICULTY_LABELS[settings["difficulty"]],
            is_selected=(self.selected == 1),
        )

        # Row 2: SFX Volume
        row_y += 55
        self._draw_setting_row(
            screen, row_y, "SFX Volume",
            str(settings["sfx_volume"]),
            is_selected=(self.selected == 2),
        )

        # Row 3: Music Volume
        row_y += 55
        self._draw_setting_row(
            screen, row_y, "Music Volume",
            str(settings["music_volume"]),
            is_selected=(self.selected == 3),
        )

        # --- Divider ---
        row_y += 55
        pygame.draw.line(screen, COLOR_GOLD_DARK,
                         (cx - 180, row_y), (cx + 180, row_y), 1)

        # --- Controls reference ---
        row_y += 20
        ctrl_title = self.font_label.render("Controls", True, COLOR_GOLD_ACCENT)
        screen.blit(ctrl_title, ctrl_title.get_rect(center=(cx, row_y)))

        row_y += 25
        controls = [
            ("Move", "WASD"),
            ("Sprint", KEY_DISPLAY.get(KEYS["sprint"], "?")),
            ("Pass", KEY_DISPLAY.get(KEYS["pass"], "?")),
            ("Shoot", KEY_DISPLAY.get(KEYS["shoot"], "?")),
            ("Punch", KEY_DISPLAY.get(KEYS["punch"], "?")),
            ("Tackle", KEY_DISPLAY.get(KEYS["tackle"], "?")),
            ("Switch Player", KEY_DISPLAY.get(KEYS["switch"], "?")),
        ]

        for label_text, key_text in controls:
            label = self.font_label.render(label_text, True, (160, 150, 130))
            key = self.font_label.render(key_text, True, COLOR_UI_TEXT)
            # Left-align label, right-align key within a centered 320px area
            left_x = cx - 160
            right_x = cx + 160
            screen.blit(label, (left_x, row_y))
            screen.blit(key, (right_x - key.get_width(), row_y))
            # Dots between
            dot_start = left_x + label.get_width() + 8
            dot_end = right_x - key.get_width() - 8
            dot_y = row_y + label.get_height() // 2
            for dx in range(int(dot_start), int(dot_end), 8):
                pygame.draw.circle(screen, (80, 70, 55), (dx, dot_y), 1)
            row_y += 24

        # --- Divider ---
        row_y += 8
        pygame.draw.line(screen, COLOR_GOLD_DARK,
                         (cx - 180, row_y), (cx + 180, row_y), 1)

        # --- Back button ---
        row_y += 30
        is_back_selected = (self.selected == 4)
        if is_back_selected:
            pill_w = 160
            pill_h = 36
            pill_rect = pygame.Rect(cx - pill_w // 2, row_y - pill_h // 2,
                                    pill_w, pill_h)
            pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, pill_rect, border_radius=6)
            pygame.draw.rect(screen, COLOR_GOLD_ACCENT, pill_rect, 2, border_radius=6)

        back_color = COLOR_DARK_WOOD if is_back_selected else COLOR_UI_TEXT
        back_text = self.font_setting.render("Back", True, back_color)
        back_rect = back_text.get_rect(center=(cx, row_y))
        screen.blit(back_text, back_rect)

        if is_back_selected:
            arrow = self.font_setting.render(">", True, COLOR_GOLD_ACCENT)
            screen.blit(arrow, (back_rect.left - 30, back_rect.top))

        # --- Hint ---
        hint = self.font_hint.render(
            "Left/Right to adjust  |  Up/Down to navigate  |  Esc to go back",
            True, (90, 80, 65)
        )
        hint_rect = hint.get_rect(center=(cx, SCREEN_HEIGHT - 25))
        screen.blit(hint, hint_rect)

    def _draw_setting_row(self, screen, y, label, value, is_selected):
        """Draw a single settings row with label and < value > selector."""
        cx = SCREEN_WIDTH // 2

        if is_selected:
            # Highlight pill
            pill_w = 440
            pill_h = 40
            pill_rect = pygame.Rect(cx - pill_w // 2, y - pill_h // 2,
                                    pill_w, pill_h)
            pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, pill_rect, border_radius=6)
            pygame.draw.rect(screen, COLOR_GOLD_ACCENT, pill_rect, 2, border_radius=6)

        # Label (left side)
        label_color = COLOR_DARK_WOOD if is_selected else COLOR_UI_TEXT
        label_surf = self.font_setting.render(label, True, label_color)
        screen.blit(label_surf, (cx - 200, y - label_surf.get_height() // 2))

        # Value with arrows (right side)
        val_color = COLOR_DARK_WOOD if is_selected else (180, 170, 150)
        if is_selected:
            val_text = f"< {value} >"
            val_surf = self.font_value.render(val_text, True, COLOR_GOLD_ACCENT)
        else:
            val_surf = self.font_value.render(value, True, val_color)
        val_rect = val_surf.get_rect(midright=(cx + 200, y))
        screen.blit(val_surf, val_rect)

    def _get_duration_label(self, seconds):
        """Get display label for a duration value."""
        for val, label in DURATION_OPTIONS:
            if val == seconds:
                return label
        return f"{seconds}s"
