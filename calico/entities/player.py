"""Player entity for Calcio Storico."""

import pygame
import math
from enum import Enum, auto
from calico.constants import (
    PLAYER_RADIUS, PLAYER_SPEED, PLAYER_SPRINT_SPEED,
    PLAYER_STAMINA_MAX, PLAYER_STAMINA_DRAIN, PLAYER_STAMINA_REGEN,
    PLAYER_CARRY_SPEED_MULT, POSITION_STATS, TEAM_MODIFIERS,
    PUNCH_COOLDOWN, TACKLE_COOLDOWN, TACKLE_SELF_RECOVERY,
    TACKLE_LUNGE_SPEED, TACKLE_LUNGE_DURATION,
    POSITION_SHORT_NAMES,
)
from calico.utils.timer import Timer


class PlayerState(Enum):
    IDLE = auto()
    RUNNING = auto()
    SPRINTING = auto()
    HAS_BALL = auto()
    PUNCHING = auto()
    TACKLING = auto()
    STUNNED = auto()


class Position(Enum):
    DATORE_INDIETRO = "datore_indietro"
    DATORE_INNANZI = "datore_innanzi"
    SCONCIATORE = "sconciatore"
    CORRIDORE = "corridore"


class Player:
    """A single player on the pitch."""

    def __init__(self, x: float, y: float, team_id: str, position: Position, player_index: int):
        self.pos = pygame.math.Vector2(x, y)
        self.vel = pygame.math.Vector2(0, 0)
        self.team_id = team_id
        self.position = position
        self.player_index = player_index

        # Stats derived from position + team modifiers
        stats = POSITION_STATS[position.value]
        team_mod = TEAM_MODIFIERS.get(team_id, {})
        speed_mod = team_mod.get("speed", 1.0)
        str_mod = team_mod.get("strength", 1.0)
        stam_mod = team_mod.get("stamina", 1.0)

        self.base_speed = PLAYER_SPEED * stats["speed"] * speed_mod
        self.sprint_speed = PLAYER_SPRINT_SPEED * stats["speed"] * speed_mod
        self.strength = stats["strength"] * str_mod
        self.tackle_range_mult = stats["tackle_range"]
        self.stamina_regen_mult = stam_mod

        # Runtime state
        self.state = PlayerState.IDLE
        self.stamina = PLAYER_STAMINA_MAX
        self.has_ball = False
        self.is_human_controlled = False
        self.facing = pygame.math.Vector2(1, 0)

        # Home position for formation resets
        self.home_pos = pygame.math.Vector2(x, y)

        # Timers
        self.stun_timer = Timer()
        self.punch_cooldown = Timer()
        self.tackle_cooldown = Timer()
        self.tackle_recovery = Timer()
        self.tackle_lunge_timer = Timer()
        self.punch_anim_timer = Timer(0.15)  # brief punch animation

    @property
    def short_name(self) -> str:
        return POSITION_SHORT_NAMES.get(self.position.value, "??")

    @property
    def speed(self) -> float:
        """Current movement speed accounting for sprint and ball carry."""
        if self.state == PlayerState.SPRINTING and self.stamina > 0:
            base = self.sprint_speed
        else:
            base = self.base_speed
        if self.has_ball:
            base *= PLAYER_CARRY_SPEED_MULT
        return base

    @property
    def radius(self) -> float:
        return PLAYER_RADIUS

    @property
    def is_active(self) -> bool:
        """Can this player act (not stunned, not in tackle recovery)?"""
        return (
            self.state != PlayerState.STUNNED
            and not self.tackle_recovery.active
            and not self.tackle_lunge_timer.active
        )

    def update(self, dt: float):
        """Tick timers, apply velocity, update state."""
        # Update timers
        if self.stun_timer.update(dt):
            # Stun just expired
            self.state = PlayerState.IDLE
        self.punch_cooldown.update(dt)
        self.tackle_cooldown.update(dt)
        self.tackle_recovery.update(dt)
        self.punch_anim_timer.update(dt)

        # Handle tackle lunge
        if self.tackle_lunge_timer.active:
            self.tackle_lunge_timer.update(dt)
            # Move in facing direction during lunge
            self.pos += self.facing * TACKLE_LUNGE_SPEED * dt * 60
            return

        # Handle stunned state
        if self.state == PlayerState.STUNNED:
            self.vel = pygame.math.Vector2(0, 0)
            return

        # Handle tackle recovery
        if self.tackle_recovery.active:
            self.vel = pygame.math.Vector2(0, 0)
            return

        # Stamina management
        if self.state == PlayerState.SPRINTING:
            self.stamina = max(0, self.stamina - PLAYER_STAMINA_DRAIN * dt * 60)
            if self.stamina <= 0:
                self.state = PlayerState.RUNNING if self.vel.length() > 0.1 else PlayerState.IDLE
        else:
            self.stamina = min(PLAYER_STAMINA_MAX, self.stamina + PLAYER_STAMINA_REGEN * self.stamina_regen_mult * dt * 60)

        # Update facing direction
        if self.vel.length() > 0.1:
            self.facing = self.vel.normalize()

        # Apply velocity
        self.pos += self.vel * dt * 60

        # Update state based on velocity
        if self.has_ball:
            self.state = PlayerState.HAS_BALL
        elif self.vel.length() > 0.1:
            # Keep SPRINTING if already sprinting, otherwise RUNNING
            if self.state != PlayerState.SPRINTING:
                self.state = PlayerState.RUNNING
        else:
            if self.state not in (PlayerState.PUNCHING, PlayerState.TACKLING):
                self.state = PlayerState.IDLE

    def apply_stun(self, duration: float):
        """Put this player into STUNNED state.

        Note: ball knock-loose must be handled by the caller BEFORE calling this,
        since the combat/physics system needs to update both player.has_ball and
        ball.carrier together to keep them in sync.
        """
        if self.state == PlayerState.STUNNED:
            return  # Can't stun-lock
        self.state = PlayerState.STUNNED
        self.stun_timer.start(duration)
        self.vel = pygame.math.Vector2(0, 0)

    def can_punch(self) -> bool:
        return self.is_active and not self.punch_cooldown.active

    def can_tackle(self) -> bool:
        return self.is_active and not self.tackle_cooldown.active

    def start_punch(self):
        """Initiate a punch action."""
        self.punch_cooldown.start(PUNCH_COOLDOWN)
        self.punch_anim_timer.start(0.15)
        self.state = PlayerState.PUNCHING

    def start_tackle(self):
        """Initiate a tackle lunge."""
        self.tackle_cooldown.start(TACKLE_COOLDOWN)
        self.tackle_lunge_timer.start(TACKLE_LUNGE_DURATION)
        self.state = PlayerState.TACKLING

    def end_tackle(self):
        """Called after tackle lunge completes."""
        self.tackle_recovery.start(TACKLE_SELF_RECOVERY)

    def reset_to_home(self):
        """Reset player to home position."""
        self.pos = pygame.math.Vector2(self.home_pos)
        self.vel = pygame.math.Vector2(0, 0)
        self.state = PlayerState.IDLE
        self.stun_timer.remaining = 0
        self.tackle_lunge_timer.remaining = 0
        self.tackle_recovery.remaining = 0
        self.has_ball = False
