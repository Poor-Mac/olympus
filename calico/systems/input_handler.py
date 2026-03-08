"""Input handler — reads keyboard state and produces player commands."""

import pygame
import math
from calico.constants import KEYS, AI_PASS_CONE_HALF_ANGLE
from calico.entities.player import PlayerState


class InputHandler:
    """Reads keyboard state and produces player commands."""

    def __init__(self):
        self.key_map = KEYS
        self._switch_pressed = False  # Edge detection for player switch

    def process(self, controlled_player, keys_pressed, ball, teammates, opponents, team):
        """Apply input to the human-controlled player."""
        if controlled_player is None:
            return

        if not controlled_player.is_active:
            return

        # --- Movement ---
        dx = 0
        dy = 0
        if keys_pressed[self.key_map["up"]]:
            dy -= 1
        if keys_pressed[self.key_map["down"]]:
            dy += 1
        if keys_pressed[self.key_map["left"]]:
            dx -= 1
        if keys_pressed[self.key_map["right"]]:
            dx += 1

        move_dir = pygame.math.Vector2(dx, dy)
        if move_dir.length() > 0:
            move_dir = move_dir.normalize()

        # Sprint
        is_sprinting = keys_pressed[self.key_map["sprint"]]
        if is_sprinting and move_dir.length() > 0 and controlled_player.stamina > 0:
            controlled_player.state = PlayerState.SPRINTING
        elif move_dir.length() > 0:
            if controlled_player.state == PlayerState.SPRINTING:
                controlled_player.state = PlayerState.RUNNING

        controlled_player.vel = move_dir * controlled_player.speed

        return {
            "move_dir": move_dir,
            "sprinting": is_sprinting,
        }

    def handle_action_event(self, event, controlled_player, ball, teammates, opponents, team, combat_system):
        """Handle key press events for actions (pass, shoot, punch, tackle, switch)."""
        if event.type != pygame.KEYDOWN:
            return None

        if controlled_player is None:
            return None

        # Switch player
        if event.key == self.key_map["switch"]:
            return "switch"

        if not controlled_player.is_active:
            return None

        # Pass
        if event.key == self.key_map["pass"]:
            if controlled_player.has_ball and ball.carrier == controlled_player:
                target = self._find_pass_target(controlled_player, teammates)
                if target is not None:
                    direction = (target.pos - controlled_player.pos)
                else:
                    direction = pygame.math.Vector2(controlled_player.facing)
                ball.pass_to(direction)
            return "pass"

        # Shoot
        if event.key == self.key_map["shoot"]:
            if controlled_player.has_ball and ball.carrier == controlled_player:
                # Shoot toward opponent's goal
                goal_target = self._get_goal_target(controlled_player, team)
                direction = goal_target - controlled_player.pos
                # Add slight random deviation
                import random
                deviation = random.uniform(-3, 3)
                direction = direction.rotate(deviation)
                ball.shoot(direction)
            return "shoot"

        # Punch
        if event.key == self.key_map["punch"]:
            if controlled_player.can_punch():
                combat_system.attempt_punch(controlled_player, opponents, ball)
            return "punch"

        # Tackle
        if event.key == self.key_map["tackle"]:
            if controlled_player.can_tackle():
                combat_system.attempt_tackle(controlled_player, opponents, ball)
            return "tackle"

        return None

    def _find_pass_target(self, passer, teammates):
        """Find the nearest teammate in a forward cone."""
        best_target = None
        best_dist = float("inf")

        for tm in teammates:
            if tm == passer:
                continue
            if not tm.is_active:
                continue

            to_tm = tm.pos - passer.pos
            dist = to_tm.length()
            if dist < 1:
                continue

            # Check if teammate is in forward cone
            angle = passer.facing.angle_to(to_tm)
            if abs(angle) <= AI_PASS_CONE_HALF_ANGLE:
                if dist < best_dist:
                    best_dist = dist
                    best_target = tm

        return best_target

    def _get_goal_target(self, player, team):
        """Get the center of the goal the player is attacking."""
        from calico.constants import GOAL_LEFT_RECT, GOAL_RIGHT_RECT
        if team.attacking_right:
            goal = GOAL_RIGHT_RECT
        else:
            goal = GOAL_LEFT_RECT
        return pygame.math.Vector2(goal.centerx, goal.centery)

    def find_switch_target(self, current_player, teammates, ball):
        """Find the best player to switch control to."""
        best = None
        best_dist = float("inf")

        for tm in teammates:
            if tm == current_player:
                continue
            dist = tm.pos.distance_to(ball.pos)
            if dist < best_dist:
                best_dist = dist
                best = tm

        return best
