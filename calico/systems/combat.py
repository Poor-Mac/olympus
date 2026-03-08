"""Combat system — punches, tackles, and their effects."""

import pygame
import math
from calico.constants import (
    PUNCH_RANGE, PUNCH_STUN_DURATION, PUNCH_CONE_HALF_ANGLE,
    TACKLE_RANGE, TACKLE_STUN_DURATION, TACKLE_CONE_HALF_ANGLE,
    COMBAT_KNOCKBACK,
)
from calico.entities.player import PlayerState


class CombatSystem:
    """Handles punches, tackles, and their effects."""

    def __init__(self):
        self.hit_events = []  # List of (attacker_pos, target_pos, type) for effects

    def clear_events(self):
        self.hit_events = []

    def attempt_punch(self, attacker, all_opponents, ball):
        """Try to punch the nearest opponent in range."""
        if not attacker.can_punch():
            return None

        attacker.start_punch()

        target = self._find_target_in_cone(
            attacker, all_opponents,
            PUNCH_RANGE * attacker.tackle_range_mult,
            PUNCH_CONE_HALF_ANGLE
        )

        if target is not None:
            self._resolve_hit(attacker, target, PUNCH_STUN_DURATION, ball, "punch")
            return target
        return None

    def attempt_tackle(self, attacker, all_opponents, ball):
        """Try to tackle the nearest opponent."""
        if not attacker.can_tackle():
            return None

        attacker.start_tackle()

        target = self._find_target_in_cone(
            attacker, all_opponents,
            TACKLE_RANGE * attacker.tackle_range_mult,
            TACKLE_CONE_HALF_ANGLE
        )

        if target is not None:
            self._resolve_hit(attacker, target, TACKLE_STUN_DURATION, ball, "tackle")
            # Ball knock-loose is now handled in _resolve_hit (before stun)

        # Attacker has recovery period after tackle regardless
        attacker.end_tackle()
        return target

    def _find_target_in_cone(self, attacker, opponents, range_px, cone_half_angle):
        """Find the closest opponent within a frontal cone."""
        best_target = None
        best_dist = float("inf")

        for opp in opponents:
            if opp.state == PlayerState.STUNNED:
                continue  # Can't stun already stunned

            dist = attacker.pos.distance_to(opp.pos)
            if dist > range_px or dist < 1:
                continue

            # Check angle
            to_opp = opp.pos - attacker.pos
            angle = attacker.facing.angle_to(to_opp)
            if abs(angle) <= cone_half_angle:
                if dist < best_dist:
                    best_dist = dist
                    best_target = opp

        return best_target

    def _resolve_hit(self, attacker, target, base_stun_duration, ball, hit_type):
        """Apply stun, knockback, and potentially knock ball loose."""
        # Knock ball loose BEFORE applying stun — apply_stun clears has_ball,
        # so we must handle the ball first while has_ball is still valid.
        if target.has_ball and ball.carrier == target:
            ball.knock_loose(attacker.pos)

        # Strength-modified stun duration
        effective_stun = base_stun_duration * (attacker.strength / target.strength)

        # Apply stun
        target.apply_stun(effective_stun)

        # Knockback
        if target.pos.distance_to(attacker.pos) > 0:
            kb_direction = (target.pos - attacker.pos).normalize()
        else:
            kb_direction = pygame.math.Vector2(1, 0)
        target.pos += kb_direction * COMBAT_KNOCKBACK

        # Record hit event for visual effects
        self.hit_events.append({
            "attacker_pos": pygame.math.Vector2(attacker.pos),
            "target_pos": pygame.math.Vector2(target.pos),
            "type": hit_type,
        })
