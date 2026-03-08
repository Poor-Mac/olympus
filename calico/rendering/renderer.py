"""Master renderer — composes all draw calls with movement dust and ball trail."""

import pygame
from calico.rendering.pitch import draw_pitch
from calico.rendering.sprites import draw_players, draw_ball
from calico.rendering.hud import HUD
from calico.rendering.effects import EffectsSystem
from calico.constants import MOVEMENT_DUST_INTERVAL, PITCH_CENTER_X, PITCH_CENTER_Y


class Renderer:
    """Composes all rendering for the match state."""

    def __init__(self):
        self.hud = HUD()
        self.effects = EffectsSystem()
        self.sprite_font = None
        self._font_initialized = False
        self._dust_timer = 0.0

    def init_fonts(self):
        """Initialize fonts (after pygame.init)."""
        if self._font_initialized:
            return
        self.sprite_font = pygame.font.Font(None, 18)
        self.hud.init_fonts()
        self._font_initialized = True

    def draw_match(self, screen, team_a, team_b, ball, match_timer, controlled_player=None):
        """Draw a complete match frame."""
        self.init_fonts()

        # 1. Pitch (cached surface)
        draw_pitch(screen)

        # 2. Effects (behind players — dust and trail are on the ground)
        self.effects.draw(screen)

        # 3. Players (draw all from both teams)
        all_players = team_a.players + team_b.players
        draw_players(screen, all_players, controlled_player, self.sprite_font)

        # 4. Ball
        draw_ball(screen, ball)

        # 5. HUD
        self.hud.draw(screen, team_a, team_b, match_timer, controlled_player)

        # 6. Screen flash overlay (on top of everything)
        self.effects.draw_flash(screen)

    def process_combat_events(self, combat_events):
        """Generate visual effects from combat events."""
        for event in combat_events:
            self.effects.spawn_hit_effect(
                event["target_pos"].x,
                event["target_pos"].y,
                event["type"]
            )

    def update_effects(self, dt, controlled_player=None, ball=None):
        """Update particle effects, spawn movement dust and ball trail."""
        self.effects.update(dt)

        # Movement dust behind controlled player
        if controlled_player is not None and controlled_player.vel.length() > 0.5:
            self._dust_timer -= dt
            if self._dust_timer <= 0:
                self.effects.spawn_movement_dust(
                    controlled_player.pos.x,
                    controlled_player.pos.y
                )
                self._dust_timer = MOVEMENT_DUST_INTERVAL
        else:
            self._dust_timer = 0.0

        # Ball trail when in flight
        if ball is not None and ball.carrier is None and ball.vel.length() > 1.0:
            self.effects.spawn_ball_trail(ball.pos.x, ball.pos.y)

    def trigger_goal_celebration(self, scoring_event):
        """Trigger goal celebration effects."""
        team_color = scoring_event["scoring_team"].primary_color
        self.effects.spawn_goal_celebration(
            PITCH_CENTER_X, PITCH_CENTER_Y, team_color
        )
        self.effects.trigger_flash((255, 220, 50), 0.4)
