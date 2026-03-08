"""Core match gameplay state — wires up all systems and runs the match."""

import pygame
from calico.states.base_state import BaseState
from calico.constants import (
    MATCH_DURATION, KICKOFF_DELAY, SCREEN_WIDTH, SCREEN_HEIGHT,
    COLOR_GOLD_ACCENT, COLOR_PARCHMENT_DARK, COLOR_DARK_WOOD,
)
from calico.entities.team import Team
from calico.entities.ball import Ball
from calico.systems.physics import PhysicsSystem
from calico.systems.combat import CombatSystem
from calico.systems.scoring import ScoringSystem
from calico.systems.input_handler import InputHandler
from calico.systems.ai.ai_controller import AIController
from calico.rendering.renderer import Renderer


class MatchState(BaseState):
    """Core gameplay — the actual match."""

    def __init__(self, game):
        super().__init__(game)
        self.team_a = None
        self.team_b = None
        self.ball = None
        self.physics = None
        self.combat = None
        self.scoring = None
        self.input_handler = None
        self.ai_player = None
        self.ai_opponent = None
        self.renderer = None
        self.match_timer = 0.0
        self.kickoff_timer = 0.0
        self.controlled_player = None
        self.player_team = None
        self.opponent_team = None
        self.is_kickoff = True
        self.match_paused = False
        self.pause_selected = 0
        self.pause_options = ["Resume", "Quit to Menu"]
        self.pause_font_title = None
        self.pause_font_option = None
        self.pause_font_hint = None
        self.last_countdown_text = None
        self.whistle_played = False

    def enter(self, **kwargs):
        # Check if we're resuming after a goal (teams already exist)
        existing_team_a = kwargs.get("team_a")
        existing_team_b = kwargs.get("team_b")
        resume_timer = kwargs.get("match_timer")

        if existing_team_a is not None and existing_team_b is not None:
            # Resuming after a goal — reuse existing teams with their scores
            self.team_a = existing_team_a
            self.team_b = existing_team_b
            self.match_timer = resume_timer if resume_timer is not None else MATCH_DURATION
        else:
            # Fresh match
            player_team_id = kwargs.get("player_team_id", "azzurri")
            opponent_team_id = kwargs.get("opponent_team_id", "rossi")
            self.team_a = Team(player_team_id, attacking_right=True)
            self.team_b = Team(opponent_team_id, attacking_right=False)
            self.match_timer = self.game.settings.get("match_duration", MATCH_DURATION)

        # Player team is team_a
        self.player_team = self.team_a
        self.opponent_team = self.team_b

        # Create ball
        self.ball = Ball(sound=self.game.sound)

        # Set up systems
        self.physics = PhysicsSystem()
        self.combat = CombatSystem(sound=self.game.sound)
        self.scoring = ScoringSystem(sound=self.game.sound)
        self.input_handler = InputHandler()

        # AI controllers
        difficulty = self.game.settings.get("difficulty", "normal")
        self.ai_player = AIController(
            self.player_team, self.opponent_team, self.ball,
            self.combat, is_player_team=True, difficulty=difficulty
        )
        self.ai_opponent = AIController(
            self.opponent_team, self.player_team, self.ball,
            self.combat, is_player_team=False, difficulty=difficulty
        )

        # Renderer
        self.renderer = Renderer()

        # Set initial controlled player (first corridore / forward)
        self._set_initial_controlled_player()

        # Kickoff
        self.kickoff_timer = KICKOFF_DELAY
        self.is_kickoff = True
        self.match_paused = False
        self.last_countdown_text = None
        self.whistle_played = False

        # Start match music
        if self.game.sound:
            self.game.sound.play_music("music_match")

        # Reset player positions
        self.team_a.reset_players()
        self.team_b.reset_players()

    def _set_initial_controlled_player(self):
        """Set the human-controlled player to the first forward."""
        for p in self.player_team.players:
            p.is_human_controlled = False

        from calico.entities.player import Position
        forwards = self.player_team.get_players_by_position(Position.CORRIDORE)
        if forwards:
            self.controlled_player = forwards[0]
        else:
            self.controlled_player = self.player_team.players[0]
        self.controlled_player.is_human_controlled = True

    def exit(self):
        """Stop music when leaving match state."""
        if self.game.sound:
            self.game.sound.stop_music()

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return

        # --- Pause handling ---
        if event.key == pygame.K_ESCAPE:
            if self.match_paused:
                # Unpause
                self.match_paused = False
            else:
                # Pause
                self.match_paused = True
                self.pause_selected = 0
            return

        if self.match_paused:
            # Navigate pause menu
            if event.key in (pygame.K_UP, pygame.K_w):
                self.pause_selected = (self.pause_selected - 1) % len(self.pause_options)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.pause_selected = (self.pause_selected + 1) % len(self.pause_options)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._select_pause_option()
            return

        # --- Normal gameplay input ---
        if self.is_kickoff:
            return

        # Handle action events (pass, shoot, punch, tackle, switch)
        result = self.input_handler.handle_action_event(
            event, self.controlled_player, self.ball,
            self.player_team.players, self.opponent_team.players,
            self.player_team, self.combat
        )

        if result == "switch":
            self._switch_player()

    def _select_pause_option(self):
        """Handle pause menu selection."""
        option = self.pause_options[self.pause_selected]
        if option == "Resume":
            self.match_paused = False
        elif option == "Quit to Menu":
            self.game.change_state("menu")

    def _switch_player(self):
        """Switch human control to a different player."""
        new_player = self.input_handler.find_switch_target(
            self.controlled_player, self.player_team.players, self.ball
        )
        if new_player is not None:
            self.controlled_player.is_human_controlled = False
            self.controlled_player = new_player
            self.controlled_player.is_human_controlled = True

    def update(self, dt):
        if self.match_paused:
            return

        # Kickoff delay
        if self.is_kickoff:
            self.kickoff_timer -= dt
            # Determine countdown text for sound triggering
            if self.kickoff_timer > 1.5:
                countdown_text = "3"
            elif self.kickoff_timer > 1.0:
                countdown_text = "2"
            elif self.kickoff_timer > 0.5:
                countdown_text = "1"
            else:
                countdown_text = "FIGHT!"
            # Play sound on text transition
            if countdown_text != self.last_countdown_text and self.game.sound:
                if countdown_text == "FIGHT!":
                    self.game.sound.play("countdown_fight")
                else:
                    self.game.sound.play("countdown_tick")
                self.last_countdown_text = countdown_text
            if self.kickoff_timer <= 0:
                self.is_kickoff = False
            return

        # Match timer
        self.match_timer -= dt
        if self.match_timer <= 0:
            self.match_timer = 0
            # Play whistle
            if not self.whistle_played and self.game.sound:
                self.game.sound.play("whistle")
                self.whistle_played = True
            # Match over!
            self.game.change_state(
                "results",
                team_a=self.team_a,
                team_b=self.team_b,
            )
            return

        # Input
        keys = pygame.key.get_pressed()
        self.input_handler.process(
            self.controlled_player, keys, self.ball,
            self.player_team.players, self.opponent_team.players,
            self.player_team
        )

        # AI
        self.ai_player.update(dt)
        self.ai_opponent.update(dt)

        # Physics
        all_players = self.team_a.players + self.team_b.players
        self.physics.update(all_players, self.ball, dt)

        # Auto-switch to teammate who has the ball
        self._auto_switch_to_ball_carrier()

        # Combat effects
        if self.combat.hit_events:
            self.renderer.process_combat_events(self.combat.hit_events)
            self.combat.clear_events()

        # Effects (movement dust + ball trail)
        self.renderer.update_effects(dt, self.controlled_player, self.ball)

        # Scoring
        score_event = self.scoring.check_score(self.ball, self.team_a, self.team_b)
        if score_event is not None:
            if score_event["type"] == "caccia":
                # Trigger celebration effects before state change
                self.renderer.trigger_goal_celebration(score_event)
                # Transition to goal celebration state
                self.game.change_state(
                    "goal",
                    scoring_event=score_event,
                    team_a=self.team_a,
                    team_b=self.team_b,
                    match_timer=self.match_timer,
                    player_team_id=self.player_team.team_id,
                    opponent_team_id=self.opponent_team.team_id,
                )
            elif score_event["type"] == "missed":
                # Brief pause, then reset (no state change needed)
                self.ball.reset_to_center()
                self._reset_for_kickoff()

    def _auto_switch_to_ball_carrier(self):
        """If a teammate has the ball, auto-switch control to them."""
        if self.ball.carrier is None:
            return
        carrier = self.ball.carrier
        # Only switch if it's on our team and not already controlled
        if carrier.team_id != self.player_team.team_id:
            return
        if carrier is self.controlled_player:
            return
        # Switch control
        self.controlled_player.is_human_controlled = False
        self.controlled_player = carrier
        self.controlled_player.is_human_controlled = True

    def _reset_for_kickoff(self):
        """Reset positions for a kickoff after a missed shot."""
        self.team_a.reset_players()
        self.team_b.reset_players()
        self._set_initial_controlled_player()
        self.is_kickoff = True
        self.kickoff_timer = KICKOFF_DELAY

    def draw(self, screen):
        self.renderer.draw_match(
            screen, self.team_a, self.team_b, self.ball,
            self.match_timer, self.controlled_player
        )

        # Kickoff overlay
        if self.is_kickoff:
            self._draw_kickoff_overlay(screen)

        # Pause overlay
        if self.match_paused:
            self._draw_pause_overlay(screen)

    def _draw_kickoff_overlay(self, screen):
        """Draw a 'KICK OFF!' overlay during the kickoff delay."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(100)
        screen.blit(overlay, (0, 0))

        font = pygame.font.Font(None, 72)
        if self.kickoff_timer > 1.5:
            text = "3"
        elif self.kickoff_timer > 1.0:
            text = "2"
        elif self.kickoff_timer > 0.5:
            text = "1"
        else:
            text = "FIGHT!"

        label = font.render(text, True, (255, 220, 100))
        rect = label.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
        screen.blit(label, rect)

    def _draw_pause_overlay(self, screen):
        """Draw the pause menu overlay."""
        # Lazy font init
        if self.pause_font_title is None:
            self.pause_font_title = pygame.font.Font(None, 64)
            self.pause_font_option = pygame.font.Font(None, 42)
            self.pause_font_hint = pygame.font.Font(None, 18)

        # Dark overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        overlay.fill((0, 0, 0))
        overlay.set_alpha(140)
        screen.blit(overlay, (0, 0))

        # Parchment card
        card_w = 300
        card_h = 220
        card_x = (SCREEN_WIDTH - card_w) // 2
        card_y = (SCREEN_HEIGHT - card_h) // 2
        pygame.draw.rect(screen, COLOR_PARCHMENT_DARK,
                         (card_x, card_y, card_w, card_h), border_radius=12)
        pygame.draw.rect(screen, COLOR_GOLD_ACCENT,
                         (card_x, card_y, card_w, card_h), 3, border_radius=12)

        cx = SCREEN_WIDTH // 2

        # Title
        title_shadow = self.pause_font_title.render("PAUSED", True, (80, 65, 45))
        screen.blit(title_shadow, title_shadow.get_rect(center=(cx + 2, card_y + 45)))
        title = self.pause_font_title.render("PAUSED", True, COLOR_GOLD_ACCENT)
        screen.blit(title, title.get_rect(center=(cx, card_y + 43)))

        # Decorative line
        pygame.draw.line(screen, COLOR_GOLD_ACCENT,
                         (card_x + 30, card_y + 72), (card_x + card_w - 30, card_y + 72), 1)

        # Options
        for i, option in enumerate(self.pause_options):
            y = card_y + 105 + i * 45
            is_selected = (i == self.pause_selected)

            if is_selected:
                pill_w = card_w - 40
                pill_h = 36
                pill_rect = pygame.Rect(cx - pill_w // 2, y - pill_h // 2,
                                        pill_w, pill_h)
                pygame.draw.rect(screen, (170, 155, 125), pill_rect, border_radius=6)
                pygame.draw.rect(screen, COLOR_GOLD_ACCENT, pill_rect, 2, border_radius=6)

            color = COLOR_DARK_WOOD if is_selected else (120, 110, 95)
            text = self.pause_font_option.render(option, True, color)
            text_rect = text.get_rect(center=(cx, y))
            screen.blit(text, text_rect)

            if is_selected:
                arrow = self.pause_font_option.render(">", True, COLOR_GOLD_ACCENT)
                screen.blit(arrow, (text_rect.left - 25, text_rect.top))

        # Hint
        hint = self.pause_font_hint.render(
            "W/S: Move  |  Enter: Select  |  Esc: Resume",
            True, (100, 90, 75)
        )
        screen.blit(hint, hint.get_rect(center=(cx, card_y + card_h - 18)))
