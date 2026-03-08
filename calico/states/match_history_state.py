"""Match history state — shows record of past matches."""

import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_UI_TEXT, COLOR_GOLD_ACCENT, COLOR_GOLD_DARK,
    COLOR_PARCHMENT_DARK, COLOR_DARK_WOOD,
)


# Result badge colors
COLOR_WIN = (60, 180, 60)
COLOR_LOSS = (200, 60, 60)
COLOR_DRAW = (200, 170, 60)

RESULT_COLORS = {"W": COLOR_WIN, "L": COLOR_LOSS, "D": COLOR_DRAW}
RESULT_LABELS = {"W": "WIN", "L": "LOSS", "D": "DRAW"}

# Layout
MAX_VISIBLE_ROWS = 8
ROW_HEIGHT = 32
LIST_TOP_Y = 200
LIST_LEFT_X = 140
LIST_RIGHT_X = SCREEN_WIDTH - 140


class MatchHistoryState(BaseState):
    """Shows the player's match history with W/L/D records."""

    def __init__(self, game):
        super().__init__(game)
        self.selected = 0      # 0 = list area, 1 = Back button
        self.scroll_offset = 0
        self.font_title = None
        self.font_record = None
        self.font_row = None
        self.font_header = None
        self.font_hint = None
        self.font_empty = None
        self.font_back = None

    def enter(self, **kwargs):
        self.selected = 0
        self.scroll_offset = 0
        if self.font_title is None:
            self.font_title = pygame.font.Font(None, 56)
            self.font_record = pygame.font.Font(None, 34)
            self.font_row = pygame.font.Font(None, 26)
            self.font_header = pygame.font.Font(None, 22)
            self.font_hint = pygame.font.Font(None, 22)
            self.font_empty = pygame.font.Font(None, 32)
            self.font_back = pygame.font.Font(None, 36)

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        history = self.game.match_history
        total = len(history)
        max_scroll = max(0, total - MAX_VISIBLE_ROWS)

        if event.key == pygame.K_ESCAPE:
            self.game.change_state("menu")
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.selected == 1:
                self.game.change_state("menu")
        elif event.key in (pygame.K_UP, pygame.K_w):
            if self.selected == 1:
                # Move from Back to list area
                self.selected = 0
            elif self.selected == 0:
                if self.scroll_offset > 0:
                    self.scroll_offset -= 1
        elif event.key in (pygame.K_DOWN, pygame.K_s):
            if self.selected == 0:
                if self.scroll_offset < max_scroll:
                    self.scroll_offset += 1
                else:
                    # At bottom of list, move to Back
                    self.selected = 1
            # If already on Back, wrap or stay
        elif event.key in (pygame.K_LEFT, pygame.K_a):
            pass
        elif event.key in (pygame.K_RIGHT, pygame.K_d):
            pass

    def update(self, dt):
        pass

    def draw(self, screen):
        # Dark brown background
        screen.fill((30, 22, 14))

        cx = SCREEN_WIDTH // 2
        history = self.game.match_history

        # Title
        shadow = self.font_title.render("MATCH HISTORY", True, (20, 15, 10))
        screen.blit(shadow, shadow.get_rect(center=(cx + 2, 52)))
        title = self.font_title.render("MATCH HISTORY", True, COLOR_GOLD_ACCENT)
        screen.blit(title, title.get_rect(center=(cx, 50)))

        # Decorative line
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (cx - 160, 80), (cx + 160, 80), 2)

        if not history:
            # Empty state
            empty = self.font_empty.render(
                "No matches played yet", True, (120, 110, 90)
            )
            screen.blit(empty, empty.get_rect(center=(cx, SCREEN_HEIGHT // 2 - 40)))

            hint2 = self.font_hint.render(
                "Play a match to see your history here!",
                True, (90, 80, 65)
            )
            screen.blit(hint2, hint2.get_rect(center=(cx, SCREEN_HEIGHT // 2 + 10)))
        else:
            self._draw_record_summary(screen, cx, history)
            self._draw_match_list(screen, cx, history)

        # Back button
        self._draw_back_button(screen, cx)

        # Hint
        if history and len(history) > MAX_VISIBLE_ROWS:
            hint_text = "Up/Down to scroll  |  Esc to go back"
        else:
            hint_text = "Esc to go back"
        hint = self.font_hint.render(hint_text, True, (90, 80, 65))
        screen.blit(hint, hint.get_rect(center=(cx, SCREEN_HEIGHT - 25)))

    def _draw_record_summary(self, screen, cx, history):
        """Draw the W-L-D record summary."""
        wins = sum(1 for m in history if m["result"] == "W")
        losses = sum(1 for m in history if m["result"] == "L")
        draws = sum(1 for m in history if m["result"] == "D")

        # Build record parts with colors
        record_y = 110

        label = self.font_record.render("Record:  ", True, (160, 150, 130))
        label_rect = label.get_rect()

        w_text = self.font_record.render(f"{wins}W", True, COLOR_WIN)
        sep1 = self.font_record.render(" - ", True, (120, 110, 90))
        l_text = self.font_record.render(f"{losses}L", True, COLOR_LOSS)
        sep2 = self.font_record.render(" - ", True, (120, 110, 90))
        d_text = self.font_record.render(f"{draws}D", True, COLOR_DRAW)

        total_w = (label.get_width() + w_text.get_width() + sep1.get_width() +
                   l_text.get_width() + sep2.get_width() + d_text.get_width())
        start_x = cx - total_w // 2

        x = start_x
        for surf in [label, w_text, sep1, l_text, sep2, d_text]:
            screen.blit(surf, (x, record_y))
            x += surf.get_width()

    def _draw_match_list(self, screen, cx, history):
        """Draw the scrollable match list."""
        # Column header divider
        pygame.draw.line(screen, COLOR_GOLD_DARK,
                         (LIST_LEFT_X, 150), (LIST_RIGHT_X, 150), 1)

        # Column headers
        header_y = 160
        headers = [
            (LIST_LEFT_X + 10, "#"),
            (LIST_LEFT_X + 50, "Result"),
            (LIST_LEFT_X + 160, "Your Team"),
            (cx + 10, "Score"),
            (cx + 130, "Opponent"),
        ]
        for hx, text in headers:
            surf = self.font_header.render(text, True, (120, 110, 90))
            screen.blit(surf, (hx, header_y))

        # Header underline
        pygame.draw.line(screen, COLOR_GOLD_DARK,
                         (LIST_LEFT_X, 182), (LIST_RIGHT_X, 182), 1)

        # Reversed history (newest first)
        reversed_history = list(reversed(history))
        total = len(reversed_history)

        # Scroll indicator (top)
        if self.scroll_offset > 0:
            arrow_up = self.font_header.render("▲ more", True, COLOR_GOLD_ACCENT)
            screen.blit(arrow_up, arrow_up.get_rect(center=(cx, LIST_TOP_Y - 8)))

        # Draw visible rows
        visible_start = self.scroll_offset
        visible_end = min(visible_start + MAX_VISIBLE_ROWS, total)

        for i in range(visible_start, visible_end):
            match = reversed_history[i]
            row_i = i - visible_start
            y = LIST_TOP_Y + row_i * ROW_HEIGHT

            # Alternate row background for readability
            if row_i % 2 == 0:
                row_rect = pygame.Rect(LIST_LEFT_X, y - 2,
                                       LIST_RIGHT_X - LIST_LEFT_X, ROW_HEIGHT)
                bg_surf = pygame.Surface((row_rect.width, row_rect.height))
                bg_surf.fill((50, 40, 28))
                bg_surf.set_alpha(80)
                screen.blit(bg_surf, row_rect)

            # Match number (original index, 1-based)
            match_num = total - i
            num_surf = self.font_row.render(str(match_num), True, (140, 130, 110))
            screen.blit(num_surf, (LIST_LEFT_X + 10, y))

            # Result badge
            result = match["result"]
            result_color = RESULT_COLORS[result]
            result_label = RESULT_LABELS[result]

            # Draw small colored badge
            badge_x = LIST_LEFT_X + 50
            badge_w = 50
            badge_h = 20
            badge_rect = pygame.Rect(badge_x, y + 1, badge_w, badge_h)
            pygame.draw.rect(screen, result_color, badge_rect, border_radius=3)
            badge_text = self.font_header.render(result_label, True, (20, 15, 10))
            screen.blit(badge_text, badge_text.get_rect(center=badge_rect.center))

            # Player team name (in team color)
            pt_surf = self.font_row.render(
                match["player_name"], True, match["player_color"]
            )
            screen.blit(pt_surf, (LIST_LEFT_X + 160, y))

            # Score
            ps = self._format_score(match["player_score"])
            os_ = self._format_score(match["opponent_score"])
            score_str = f"{ps} - {os_}"
            score_surf = self.font_row.render(score_str, True, COLOR_UI_TEXT)
            screen.blit(score_surf, (cx + 10, y))

            # Opponent team name (in team color)
            ot_surf = self.font_row.render(
                match["opponent_name"], True, match["opponent_color"]
            )
            screen.blit(ot_surf, (cx + 130, y))

        # Scroll indicator (bottom)
        if visible_end < total:
            list_bottom_y = LIST_TOP_Y + MAX_VISIBLE_ROWS * ROW_HEIGHT + 4
            arrow_down = self.font_header.render("▼ more", True, COLOR_GOLD_ACCENT)
            screen.blit(arrow_down, arrow_down.get_rect(center=(cx, list_bottom_y)))

        # Bottom divider
        div_y = LIST_TOP_Y + min(MAX_VISIBLE_ROWS, total) * ROW_HEIGHT + 15
        pygame.draw.line(screen, COLOR_GOLD_DARK,
                         (LIST_LEFT_X, div_y), (LIST_RIGHT_X, div_y), 1)

    def _draw_back_button(self, screen, cx):
        """Draw the Back button."""
        # Position Back button below the list area
        history = self.game.match_history
        if history:
            visible_count = min(MAX_VISIBLE_ROWS, len(history))
            back_y = LIST_TOP_Y + visible_count * ROW_HEIGHT + 50
        else:
            back_y = SCREEN_HEIGHT // 2 + 70

        # Ensure minimum position
        back_y = max(back_y, 480)

        is_selected = (self.selected == 1)

        if is_selected:
            pill_w = 160
            pill_h = 36
            pill_rect = pygame.Rect(cx - pill_w // 2, back_y - pill_h // 2,
                                    pill_w, pill_h)
            pygame.draw.rect(screen, COLOR_PARCHMENT_DARK, pill_rect, border_radius=6)
            pygame.draw.rect(screen, COLOR_GOLD_ACCENT, pill_rect, 2, border_radius=6)

        back_color = COLOR_DARK_WOOD if is_selected else COLOR_UI_TEXT
        back_text = self.font_back.render("Back", True, back_color)
        back_rect = back_text.get_rect(center=(cx, back_y))
        screen.blit(back_text, back_rect)

        if is_selected:
            arrow = self.font_back.render(">", True, COLOR_GOLD_ACCENT)
            screen.blit(arrow, (back_rect.left - 30, back_rect.top))

    def _format_score(self, score):
        """Format a score value for display."""
        if score == int(score):
            return str(int(score))
        return f"{score:.1f}"
