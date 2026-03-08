"""AI controller — coordinates AI for one team."""

import pygame
from calico.entities.player import Position, PlayerState
from calico.constants import AI_DIFFICULTY_PRESETS
from calico.systems.ai.roles import ai_decide


class AIController:
    """Coordinates AI for one team (either opponent or player's teammates)."""

    def __init__(self, team, opponent_team, ball, combat_system,
                 is_player_team=False, difficulty="normal"):
        self.team = team
        self.opponent_team = opponent_team
        self.ball = ball
        self.combat_system = combat_system
        self.is_player_team = is_player_team
        self.difficulty = AI_DIFFICULTY_PRESETS.get(difficulty,
                                                    AI_DIFFICULTY_PRESETS["normal"])

    def update(self, dt):
        """Tick AI decisions for all non-human-controlled players on this team."""
        # Determine the designated ball chaser — only ONE player should chase a loose ball
        designated_chaser = self._pick_ball_chaser()

        # Pick a second pressurer for when the opponent has the ball
        second_pressurer = self._pick_second_pressurer(designated_chaser)

        context = {
            "ball": self.ball,
            "own_team": self.team,
            "opp_team": self.opponent_team,
            "teammates": self.team.players,
            "opponents": self.opponent_team.players,
            "combat_system": self.combat_system,
            "dt": dt,
            "designated_chaser": designated_chaser,
            "second_pressurer": second_pressurer,
            "difficulty": self.difficulty,
        }

        for player in self.team.players:
            if player.is_human_controlled:
                continue
            if not player.is_active:
                continue
            ai_decide(player, context)

    def _pick_ball_chaser(self):
        """Pick the single best player to chase a loose ball (or pressure the carrier)."""
        ball = self.ball

        best = None
        best_dist = float("inf")

        for player in self.team.players:
            if player.is_human_controlled:
                continue
            if not player.is_active:
                continue
            if player.has_ball:
                continue
            # Goalkeepers shouldn't be the designated chaser
            if player.position == Position.DATORE_INDIETRO:
                continue

            dist = player.pos.distance_to(ball.pos)
            if dist < best_dist:
                best_dist = dist
                best = player

        return best

    def _pick_second_pressurer(self, first_chaser):
        """Pick a second player to also pressure the ball carrier."""
        ball = self.ball

        best = None
        best_dist = float("inf")

        for player in self.team.players:
            if player.is_human_controlled:
                continue
            if not player.is_active:
                continue
            if player.has_ball:
                continue
            if player == first_chaser:
                continue
            if player.position == Position.DATORE_INDIETRO:
                continue

            dist = player.pos.distance_to(ball.pos)
            if dist < best_dist:
                best_dist = dist
                best = player

        return best
