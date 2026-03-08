"""Position-specific AI strategies."""

import pygame
import random
from calico.constants import (
    AI_AGGRESSION, AI_CHASE_BALL_DISTANCE,
    GOAL_LEFT_RECT, GOAL_RIGHT_RECT,
)
from calico.entities.player import Position, PlayerState
from calico.systems.ai.behaviors import (
    behavior_chase_ball, behavior_return_to_home,
    behavior_support_carrier, behavior_attack_carrier,
    behavior_guard_goal, behavior_advance_with_ball,
    behavior_shoot_if_close, behavior_pass_to_teammate,
    behavior_hold_position_advanced,
)


def get_own_goal_rect(team):
    """Get the goal rect that this team defends."""
    if team.attacking_right:
        return GOAL_LEFT_RECT  # Defending left
    else:
        return GOAL_RIGHT_RECT  # Defending right


def get_opponent_goal_rect(team):
    """Get the goal rect that this team attacks."""
    if team.attacking_right:
        return GOAL_RIGHT_RECT
    else:
        return GOAL_LEFT_RECT


def _is_pressurer(player, ctx):
    """Is this player one of the designated pressurers?"""
    return player == ctx["designated_chaser"] or player == ctx["second_pressurer"]


def ai_decide(player, context):
    """Route to position-specific AI."""
    pos_map = {
        Position.DATORE_INDIETRO: ai_datore_indietro,
        Position.DATORE_INNANZI: ai_datore_innanzi,
        Position.SCONCIATORE: ai_sconciatore,
        Position.CORRIDORE: ai_corridore,
    }
    handler = pos_map.get(player.position, ai_corridore)
    handler(player, context)


def ai_datore_indietro(player, ctx):
    """Goalkeeper AI: guard the goal, only venture out for very close loose balls."""
    own_goal = get_own_goal_rect(ctx["own_team"])
    ball = ctx["ball"]

    # If we have the ball, clear it (pass to teammate)
    if player.has_ball:
        goal_pos = pygame.math.Vector2(
            get_opponent_goal_rect(ctx["own_team"]).centerx,
            get_opponent_goal_rect(ctx["own_team"]).centery,
        )
        behavior_pass_to_teammate(player, ctx["teammates"], ball, goal_pos,
                                  difficulty=ctx.get("difficulty"))
        return

    # If ball is very close and loose, grab it
    ball_dist = player.pos.distance_to(ball.pos)
    if ball.is_loose and ball_dist < 60:
        behavior_chase_ball(player, ball, ctx["dt"])
        return

    # Otherwise guard the goal
    behavior_guard_goal(player, ball, own_goal, ctx["dt"])


def ai_datore_innanzi(player, ctx):
    """Fullback AI: stay near the defensive third, tackle opponents near goal, clear ball."""
    own_goal = get_own_goal_rect(ctx["own_team"])
    opp_goal = get_opponent_goal_rect(ctx["own_team"])
    ball = ctx["ball"]
    pressurer = _is_pressurer(player, ctx)

    # If we have the ball, pass forward or advance
    if player.has_ball:
        goal_pos = pygame.math.Vector2(opp_goal.centerx, opp_goal.centery)
        if not behavior_pass_to_teammate(player, ctx["teammates"], ball, goal_pos,
                                         difficulty=ctx.get("difficulty")):
            behavior_advance_with_ball(player, opp_goal, ctx["opponents"], ctx["dt"])
        return

    # If opponent has ball near our goal, attack the carrier
    carrier = ball.carrier
    if carrier is not None and carrier.team_id != player.team_id:
        carrier_to_goal = carrier.pos.distance_to(
            pygame.math.Vector2(own_goal.centerx, own_goal.centery)
        )
        if carrier_to_goal < 350 or pressurer:
            behavior_attack_carrier(
                player, carrier, ball,
                ctx["combat_system"], ctx["opponents"], ctx["dt"]
            )
            return

    # Chase ball if designated chaser and ball is nearby
    if pressurer and ball.is_loose:
        ball_dist = player.pos.distance_to(ball.pos)
        if ball_dist < 250:
            behavior_chase_ball(player, ball, ctx["dt"])
            return

    # Otherwise stay near home position
    behavior_return_to_home(player, ctx["dt"])


def ai_sconciatore(player, ctx):
    """Halfback/Enforcer AI: aggressive, seeks out and fights opponents."""
    ball = ctx["ball"]
    opp_goal = get_opponent_goal_rect(ctx["own_team"])
    pressurer = _is_pressurer(player, ctx)

    # If we have the ball, either shoot or pass
    if player.has_ball:
        goal_pos = pygame.math.Vector2(opp_goal.centerx, opp_goal.centery)
        if not behavior_shoot_if_close(player, opp_goal, ball,
                                       difficulty=ctx.get("difficulty")):
            if not behavior_pass_to_teammate(player, ctx["teammates"], ball, goal_pos,
                                             difficulty=ctx.get("difficulty")):
                behavior_advance_with_ball(player, opp_goal, ctx["opponents"], ctx["dt"])
        return

    carrier = ball.carrier

    # If opponent has ball, pressurers go after the carrier
    if carrier is not None and carrier.team_id != player.team_id:
        if pressurer or player.pos.distance_to(carrier.pos) < 120:
            behavior_attack_carrier(
                player, carrier, ball,
                ctx["combat_system"], ctx["opponents"], ctx["dt"]
            )
            return

    # Look for nearby opponents to fight (enforcer role)
    aggression = AI_AGGRESSION.get(player.position.value, 0.3)
    diff = ctx.get("difficulty")
    aggression_mult = diff.get("aggression_mult", 1.0) if diff else 1.0
    if random.random() < aggression * aggression_mult * 0.15:
        nearest_opp = _find_nearest_active_opponent(player, ctx["opponents"])
        if nearest_opp is not None and player.pos.distance_to(nearest_opp.pos) < 80:
            behavior_attack_carrier(
                player, nearest_opp, ball,
                ctx["combat_system"], ctx["opponents"], ctx["dt"]
            )
            return

    # Designated chaser chases a loose ball
    if pressurer and ball.is_loose:
        behavior_chase_ball(player, ball, ctx["dt"])
        return

    # Support ball carrier teammate
    if carrier is not None and carrier.team_id == player.team_id:
        behavior_support_carrier(player, carrier, opp_goal, ctx["dt"])
        return

    # Hold position between home and attack
    behavior_hold_position_advanced(player, ball, opp_goal, ctx["dt"])


def ai_corridore(player, ctx):
    """Forward AI: drive toward goal, get open for passes, pressure opponents."""
    ball = ctx["ball"]
    opp_goal = get_opponent_goal_rect(ctx["own_team"])
    pressurer = _is_pressurer(player, ctx)

    # If we have the ball, advance and shoot
    if player.has_ball:
        if not behavior_shoot_if_close(player, opp_goal, ball,
                                       difficulty=ctx.get("difficulty")):
            behavior_advance_with_ball(player, opp_goal, ctx["opponents"], ctx["dt"])
        return

    carrier = ball.carrier

    # If teammate has ball, get open for a pass
    if carrier is not None and carrier.team_id == player.team_id:
        behavior_support_carrier(player, carrier, opp_goal, ctx["dt"])
        return

    # If opponent has ball, pressurers go after the carrier
    if carrier is not None and carrier.team_id != player.team_id:
        if pressurer or player.pos.distance_to(carrier.pos) < 100:
            behavior_attack_carrier(
                player, carrier, ball,
                ctx["combat_system"], ctx["opponents"], ctx["dt"]
            )
            return

    # Designated chaser chases a loose ball
    if pressurer and ball.is_loose:
        behavior_chase_ball(player, ball, ctx["dt"])
        return

    # Non-pressurers hold an attacking position
    behavior_hold_position_advanced(player, ball, opp_goal, ctx["dt"])


def _find_nearest_active_opponent(player, opponents):
    """Find the nearest non-stunned opponent."""
    nearest = None
    nearest_dist = float("inf")
    for opp in opponents:
        if opp.state == PlayerState.STUNNED:
            continue
        dist = player.pos.distance_to(opp.pos)
        if dist < nearest_dist:
            nearest_dist = dist
            nearest = opp
    return nearest
