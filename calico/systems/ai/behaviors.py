"""AI behavior functions for player actions."""

import pygame
import math
import random
from calico.constants import (
    AI_SHOOT_DISTANCE, AI_SHOT_ACCURACY, AI_PASS_ACCURACY,
    AI_PASS_CONE_HALF_ANGLE, BALL_PICKUP_RANGE,
    PITCH_RECT, AI_DIFFICULTY_PRESETS,
)
from calico.entities.player import PlayerState


def behavior_chase_ball(player, ball, dt):
    """Move toward the ball."""
    to_ball = ball.pos - player.pos
    dist = to_ball.length()
    if dist > 1:
        player.vel = to_ball.normalize() * player.base_speed
        player.facing = to_ball.normalize()


def behavior_return_to_home(player, dt):
    """Move back toward home position in formation."""
    to_home = player.home_pos - player.pos
    dist = to_home.length()
    if dist > 10:
        player.vel = to_home.normalize() * player.base_speed * 0.8
    else:
        player.vel = pygame.math.Vector2(0, 0)


def behavior_support_carrier(player, carrier, goal_rect, dt):
    """Move to an open position near the ball carrier to receive a pass.

    Uses a stable offset derived from the player's index to avoid jittering.
    """
    # Direction toward the opponent's goal
    goal_center = pygame.math.Vector2(goal_rect.centerx, goal_rect.centery)
    to_goal_dir = goal_center - carrier.pos
    if to_goal_dir.length() > 1:
        to_goal_dir = to_goal_dir.normalize()
    else:
        to_goal_dir = pygame.math.Vector2(1, 0)

    # Stable offset based on player index (no random jittering)
    # Spread players out to different sides
    side = 1 if player.player_index % 2 == 0 else -1
    spread = 50 + (player.player_index % 3) * 30  # 50, 80, or 110

    # Perpendicular to goal direction
    perp = pygame.math.Vector2(-to_goal_dir.y, to_goal_dir.x)

    # Target: ahead of carrier and to the side
    target = carrier.pos + to_goal_dir * 100 + perp * side * spread

    # Clamp to pitch
    target.x = max(PITCH_RECT.left + 20, min(PITCH_RECT.right - 20, target.x))
    target.y = max(PITCH_RECT.top + 20, min(PITCH_RECT.bottom - 20, target.y))

    to_target = target - player.pos
    if to_target.length() > 15:
        player.vel = to_target.normalize() * player.base_speed * 0.9
        player.facing = to_target.normalize()
    else:
        player.vel = pygame.math.Vector2(0, 0)


def behavior_attack_carrier(player, carrier, ball, combat_system, opponents, dt):
    """Move toward the ball carrier and attempt a tackle or punch."""
    to_carrier = carrier.pos - player.pos
    dist = to_carrier.length()

    if dist > 1:
        # Sprint toward the carrier (faster pursuit)
        player.vel = to_carrier.normalize() * player.sprint_speed
        player.facing = to_carrier.normalize()

    # Try to tackle when close enough — generous range so tackles actually land
    if dist < 60 and player.can_tackle():
        combat_system.attempt_tackle(player, opponents, ball)
    elif dist < 45 and player.can_punch():
        combat_system.attempt_punch(player, opponents, ball)


def behavior_guard_goal(player, ball, goal_rect, dt):
    """Stay between the ball and the goal, tracking laterally.

    The guard position stays INSIDE the pitch, near the goal line.
    """
    goal_center = pygame.math.Vector2(goal_rect.centerx, goal_rect.centery)

    # The goalkeeper should position INSIDE the pitch, near the goal opening
    # Determine which side of the pitch the goal is on
    pitch_cx = PITCH_RECT.centerx
    if goal_center.x < pitch_cx:
        # Left goal — keeper stays just inside left edge
        guard_x = PITCH_RECT.left + 25
    else:
        # Right goal — keeper stays just inside right edge
        guard_x = PITCH_RECT.right - 25

    # Track the ball's Y position, but stay within the goal range
    goal_top = goal_rect.top
    goal_bottom = goal_rect.bottom
    guard_y = max(goal_top, min(goal_bottom, ball.pos.y))

    guard_pos = pygame.math.Vector2(guard_x, guard_y)

    to_guard = guard_pos - player.pos
    if to_guard.length() > 8:
        player.vel = to_guard.normalize() * player.base_speed
    else:
        player.vel = pygame.math.Vector2(0, 0)

    # Face the ball
    to_ball_dir = ball.pos - player.pos
    if to_ball_dir.length() > 1:
        player.facing = to_ball_dir.normalize()


def behavior_advance_with_ball(player, goal_rect, all_opponents, dt):
    """Carry ball toward the opponent's goal, dodge opponents."""
    goal_center = pygame.math.Vector2(goal_rect.centerx, goal_rect.centery)
    to_goal = goal_center - player.pos
    dist_to_goal = to_goal.length()

    if dist_to_goal < 1:
        player.vel = pygame.math.Vector2(0, 0)
        return

    # Check for nearby opponents and try to dodge
    dodge = pygame.math.Vector2(0, 0)
    for opp in all_opponents:
        if opp.state == PlayerState.STUNNED:
            continue
        to_opp = opp.pos - player.pos
        opp_dist = to_opp.length()
        if 0 < opp_dist < 60:
            # Dodge away from opponent
            dodge -= to_opp.normalize() * (60 - opp_dist) / 60

    move_dir = to_goal.normalize()
    if dodge.length() > 0:
        move_dir = (move_dir + dodge.normalize() * 0.5).normalize()

    player.vel = move_dir * player.speed
    player.facing = move_dir


def behavior_hold_position_advanced(player, ball, goal_rect, dt):
    """Move to an attacking position between home and the opponent's goal.

    Used by forwards and midfielders who aren't the designated ball chaser.
    """
    goal_center = pygame.math.Vector2(goal_rect.centerx, goal_rect.centery)

    # Position between home and goal, biased toward home
    target = pygame.math.Vector2(
        player.home_pos.x + (goal_center.x - player.home_pos.x) * 0.25,
        player.home_pos.y
    )

    # Clamp to pitch
    target.x = max(PITCH_RECT.left + 20, min(PITCH_RECT.right - 20, target.x))
    target.y = max(PITCH_RECT.top + 20, min(PITCH_RECT.bottom - 20, target.y))

    to_target = target - player.pos
    if to_target.length() > 15:
        player.vel = to_target.normalize() * player.base_speed * 0.7
        player.facing = to_target.normalize()
    else:
        player.vel = pygame.math.Vector2(0, 0)

    # Face the ball if nearby
    to_ball = ball.pos - player.pos
    if to_ball.length() < 300 and to_ball.length() > 1:
        player.facing = to_ball.normalize()


def behavior_shoot_if_close(player, goal_rect, ball, difficulty=None):
    """If close enough to the goal, take a shot. Returns True if shot taken."""
    goal_center = pygame.math.Vector2(goal_rect.centerx, goal_rect.centery)
    dist = player.pos.distance_to(goal_center)

    shot_accuracy = AI_SHOT_ACCURACY
    if difficulty is not None:
        shot_accuracy = difficulty.get("shot_accuracy", AI_SHOT_ACCURACY)

    if dist < AI_SHOOT_DISTANCE and player.has_ball and ball.carrier == player:
        # Aim at goal with accuracy roll
        direction = goal_center - player.pos
        if random.random() > shot_accuracy:
            # Miss — deviate the shot
            deviation = random.uniform(-20, 20)
            direction = direction.rotate(deviation)
        else:
            # On target with slight randomness
            deviation = random.uniform(-5, 5)
            direction = direction.rotate(deviation)
        ball.shoot(direction)
        return True
    return False


def behavior_pass_to_teammate(player, teammates, ball, goal_pos, difficulty=None):
    """Find open teammate and pass. Returns True if pass attempted."""
    if not player.has_ball or ball.carrier != player:
        return False

    pass_accuracy = AI_PASS_ACCURACY
    if difficulty is not None:
        pass_accuracy = difficulty.get("pass_accuracy", AI_PASS_ACCURACY)

    best_target = None
    best_score = -1

    for tm in teammates:
        if tm == player:
            continue
        if not tm.is_active:
            continue

        to_tm = tm.pos - player.pos
        dist = to_tm.length()
        if dist < 30 or dist > 400:
            continue

        # Score based on: closer to goal is better, not too far from passer
        to_goal_dist = tm.pos.distance_to(goal_pos)
        score = 1000 - to_goal_dist - dist * 0.5

        if score > best_score:
            best_score = score
            best_target = tm

    if best_target is not None:
        direction = best_target.pos - player.pos
        # Accuracy roll
        if random.random() > pass_accuracy:
            deviation = random.uniform(-15, 15)
            direction = direction.rotate(deviation)
        ball.pass_to(direction)
        return True
    return False
