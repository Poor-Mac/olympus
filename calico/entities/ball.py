"""Ball entity for Calcio Storico."""

import pygame
import random
import math
from calico.constants import (
    BALL_RADIUS, BALL_FRICTION, BALL_PICKUP_RANGE,
    BALL_PASS_SPEED, BALL_SHOT_SPEED, BALL_LOOSE_SPEED,
    BALL_GRACE_PERIOD, BALL_BOUNCE_DAMPING,
    PITCH_RECT, PITCH_CENTER_X, PITCH_CENTER_Y,
    GOAL_LEFT_RECT, GOAL_RIGHT_RECT,
)
from calico.utils.timer import Timer


class Ball:
    """The game ball. Can be held by a player, in flight, or loose on the ground."""

    def __init__(self, x: float = None, y: float = None, sound=None):
        if x is None:
            x = PITCH_CENTER_X
        if y is None:
            y = PITCH_CENTER_Y
        self.pos = pygame.math.Vector2(x, y)
        self.vel = pygame.math.Vector2(0, 0)
        self.carrier = None  # Player who holds it
        self.is_loose = True
        self.is_shot = False  # True when in-flight toward goal
        self.last_team_id = None  # Team that last possessed the ball
        self.grace_timer = Timer()  # Prevents instant re-grab after knock-loose
        self.grace_team_id = None  # Team that knocked ball loose (can't re-grab during grace)
        self.sound = sound

        # Release tracking — prevents the passer/shooter from re-grabbing their own release
        self.released_by = None       # Player who intentionally released (pass/shoot)
        self.release_grace = Timer()  # How long the releaser is blocked from re-grabbing

    @property
    def radius(self) -> float:
        return BALL_RADIUS

    def update(self, dt: float):
        """Apply velocity and friction. If carried, snap to carrier."""
        self.grace_timer.update(dt)
        self.release_grace.update(dt)

        if self.carrier is not None:
            # Snap ball to carrier position, offset in facing direction
            offset = self.carrier.facing * 14
            self.pos = self.carrier.pos + offset
            self.vel = pygame.math.Vector2(0, 0)
            self.is_loose = False
            self.is_shot = False
            return

        # Ball is free — apply physics
        if self.vel.length() > 0.1:
            self.pos += self.vel * dt * 60
            self.vel *= BALL_FRICTION
        else:
            self.vel = pygame.math.Vector2(0, 0)
            self.is_shot = False

        # Bounce off top/bottom fences
        if self.pos.y - BALL_RADIUS < PITCH_RECT.top:
            self.pos.y = PITCH_RECT.top + BALL_RADIUS
            self.vel.y = abs(self.vel.y) * BALL_BOUNCE_DAMPING
            if self.sound:
                self.sound.play("ball_bounce")
        elif self.pos.y + BALL_RADIUS > PITCH_RECT.bottom:
            self.pos.y = PITCH_RECT.bottom - BALL_RADIUS
            self.vel.y = -abs(self.vel.y) * BALL_BOUNCE_DAMPING
            if self.sound:
                self.sound.play("ball_bounce")

        # Bounce off left/right walls — but let the ball through goal openings
        # Left wall
        if self.pos.x - BALL_RADIUS < PITCH_RECT.left:
            in_goal_opening = GOAL_LEFT_RECT.top <= self.pos.y <= GOAL_LEFT_RECT.bottom
            if not in_goal_opening:
                # Hit the wall (not the goal opening) — bounce back
                self.pos.x = PITCH_RECT.left + BALL_RADIUS
                self.vel.x = abs(self.vel.x) * BALL_BOUNCE_DAMPING
                if self.sound:
                    self.sound.play("ball_bounce")

        # Right wall
        if self.pos.x + BALL_RADIUS > PITCH_RECT.right:
            in_goal_opening = GOAL_RIGHT_RECT.top <= self.pos.y <= GOAL_RIGHT_RECT.bottom
            if not in_goal_opening:
                self.pos.x = PITCH_RECT.right - BALL_RADIUS
                self.vel.x = -abs(self.vel.x) * BALL_BOUNCE_DAMPING
                if self.sound:
                    self.sound.play("ball_bounce")

        # Safety clamp — if ball somehow goes way off-screen, reset it
        # (goal depth is 30px, allow a small margin past that for scoring detection)
        max_off = 100
        if (self.pos.x < PITCH_RECT.left - max_off
                or self.pos.x > PITCH_RECT.right + max_off
                or self.pos.y < PITCH_RECT.top - max_off
                or self.pos.y > PITCH_RECT.bottom + max_off):
            self.reset_to_center()

    def attach_to(self, player):
        """Player picks up the ball."""
        self.carrier = player
        self.is_loose = False
        self.is_shot = False
        self.last_team_id = player.team_id
        player.has_ball = True
        # Clear release tracking — ball has been caught
        self.released_by = None
        self.release_grace.remaining = 0
        if self.sound:
            self.sound.play("ball_pickup")

    def release(self, direction: pygame.math.Vector2, speed: float):
        """Throw/pass the ball in a direction at a speed."""
        releasing_player = self.carrier
        if self.carrier is not None:
            self.carrier.has_ball = False
        self.carrier = None
        self.is_loose = True
        if direction.length() > 0:
            self.vel = direction.normalize() * speed
        else:
            self.vel = pygame.math.Vector2(speed, 0)

        # Prevent the releasing player from instantly re-grabbing
        # Other players (teammates for passes, opponents for interceptions) can still pick it up
        self.released_by = releasing_player
        self.release_grace.start(0.4)

    def shoot(self, direction: pygame.math.Vector2):
        """Shoot the ball toward a goal."""
        self.release(direction, BALL_SHOT_SPEED)
        self.is_shot = True
        if self.sound:
            self.sound.play("ball_shoot")

    def pass_to(self, direction: pygame.math.Vector2):
        """Pass the ball to a teammate."""
        self.release(direction, BALL_PASS_SPEED)
        if self.sound:
            self.sound.play("ball_kick")

    def knock_loose(self, attacker_pos: pygame.math.Vector2):
        """Ball is knocked free from a tackle/punch."""
        if self.carrier is not None:
            self.carrier.has_ball = False
            knocked_team = self.carrier.team_id
        else:
            knocked_team = None

        self.carrier = None
        self.is_loose = True
        self.is_shot = False

        # Ball flies away from attacker
        if attacker_pos is not None:
            away = self.pos - attacker_pos
            if away.length() > 0:
                away = away.normalize()
            else:
                away = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
            # Add some randomness
            angle = random.uniform(-0.5, 0.5)
            away = away.rotate(math.degrees(angle))
            self.vel = away * BALL_LOOSE_SPEED
        else:
            angle = random.uniform(0, 360)
            self.vel = pygame.math.Vector2(BALL_LOOSE_SPEED, 0).rotate(angle)

        # Grace period — nobody can grab during this time
        self.grace_timer.start(BALL_GRACE_PERIOD)
        self.grace_team_id = None

        # Clear any release tracking (knock-loose overrides pass/shoot grace)
        self.released_by = None
        self.release_grace.remaining = 0

        if self.sound:
            self.sound.play("ball_loose")

    def can_be_picked_up_by(self, player) -> bool:
        """Check if this player can pick up the ball right now."""
        if not self.is_loose:
            return False
        if self.carrier is not None:
            return False
        # During knock-loose grace period, nobody can grab
        if self.grace_timer.active:
            return False
        # During release grace, only the releasing player is blocked
        # (teammates can catch passes, opponents can intercept)
        if self.release_grace.active and player is self.released_by:
            return False
        dist = self.pos.distance_to(player.pos)
        return dist < BALL_PICKUP_RANGE

    def reset_to_center(self):
        """Reset ball to center of pitch."""
        self.pos = pygame.math.Vector2(PITCH_CENTER_X, PITCH_CENTER_Y)
        self.vel = pygame.math.Vector2(0, 0)
        if self.carrier is not None:
            self.carrier.has_ball = False
        self.carrier = None
        self.is_loose = True
        self.is_shot = False
        self.grace_timer.remaining = 0
        self.released_by = None
        self.release_grace.remaining = 0
