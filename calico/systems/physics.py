"""Physics system — movement, collisions, boundary checks, ball pickup, ball contesting."""

import pygame
import random
from calico.constants import (
    PITCH_RECT, PLAYER_RADIUS, BALL_PICKUP_RANGE,
    GOAL_LEFT_RECT, GOAL_RIGHT_RECT,
)
from calico.entities.player import PlayerState


class PhysicsSystem:
    """Handles movement, boundary enforcement, and entity collisions."""

    def __init__(self):
        self.pitch_rect = PITCH_RECT

    def update(self, players, ball, dt):
        """Main physics tick."""
        # Move all players
        for player in players:
            player.update(dt)
            self._clamp_player_to_pitch(player)

        # Move ball
        ball.update(dt)

        # Player-player collision resolution + ball contesting
        self._resolve_player_collisions(players, ball)

        # Ball pickup
        self._check_ball_pickup(players, ball)

    def _clamp_player_to_pitch(self, player):
        """Keep a player inside the pitch boundaries."""
        r = player.radius
        if player.pos.x - r < self.pitch_rect.left:
            player.pos.x = self.pitch_rect.left + r
        elif player.pos.x + r > self.pitch_rect.right:
            player.pos.x = self.pitch_rect.right - r

        if player.pos.y - r < self.pitch_rect.top:
            player.pos.y = self.pitch_rect.top + r
        elif player.pos.y + r > self.pitch_rect.bottom:
            player.pos.y = self.pitch_rect.bottom - r

    def _resolve_player_collisions(self, players, ball):
        """Soft-body push: if two players overlap, push them apart.

        Also contests the ball — if an opponent bumps into the carrier,
        there's a chance the ball gets knocked loose (body check).
        """
        for i in range(len(players)):
            for j in range(i + 1, len(players)):
                p1 = players[i]
                p2 = players[j]
                dist = p1.pos.distance_to(p2.pos)
                min_dist = p1.radius + p2.radius
                if dist < min_dist and dist > 0:
                    # Push apart
                    overlap = min_dist - dist
                    direction = (p2.pos - p1.pos).normalize()
                    p1.pos -= direction * (overlap * 0.5)
                    p2.pos += direction * (overlap * 0.5)

                    # Ball contesting on body contact between opposing players
                    if p1.team_id != p2.team_id:
                        self._contest_ball(p1, p2, ball)

    def _contest_ball(self, p1, p2, ball):
        """When two opposing players collide, the ball carrier may lose it."""
        carrier = None
        challenger = None
        if p1.has_ball and ball.carrier == p1:
            carrier = p1
            challenger = p2
        elif p2.has_ball and ball.carrier == p2:
            carrier = p2
            challenger = p1
        else:
            return

        # Skip if challenger is stunned
        if challenger.state == PlayerState.STUNNED:
            return

        # Contest: strength-based chance to knock ball loose on body contact
        # Higher challenger strength relative to carrier = higher steal chance
        steal_chance = 0.04 * (challenger.strength / carrier.strength)
        if random.random() < steal_chance:
            ball.knock_loose(challenger.pos)

    def _check_ball_pickup(self, players, ball):
        """If ball is loose and a player is within pickup range, they grab it."""
        if not ball.is_loose or ball.carrier is not None:
            return

        closest_player = None
        closest_dist = float("inf")

        for player in players:
            if not player.is_active:
                continue
            if player.has_ball:
                continue
            if not ball.can_be_picked_up_by(player):
                continue
            dist = ball.pos.distance_to(player.pos)
            # Slight priority to the team that last had the ball
            if player.team_id == ball.last_team_id:
                dist *= 0.9
            if dist < closest_dist:
                closest_dist = dist
                closest_player = player

        if closest_player is not None:
            ball.attach_to(closest_player)
