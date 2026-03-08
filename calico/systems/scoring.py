"""Scoring system — caccia detection, missed shots, side switching."""

import pygame
from calico.constants import (
    CACCIA_POINTS, MISSED_SHOT_PENALTY,
    GOAL_LEFT_RECT, GOAL_RIGHT_RECT,
    PITCH_RECT, BALL_RADIUS,
)


class ScoringSystem:
    """Manages caccia scoring, missed-shot penalties, and side switching."""

    def __init__(self, sound=None):
        self.last_event = None
        self.sound = sound

    def check_score(self, ball, team_a, team_b):
        """
        Check if the ball has entered a goal or gone behind the goal line.
        Returns a scoring event dict or None.

        team_a attacks right, team_b attacks left (initially).
        """
        if ball.carrier is not None:
            return None  # Ball is held, can't score

        bx = ball.pos.x
        by = ball.pos.y

        # Check left side — ball has crossed the left pitch edge
        if bx - BALL_RADIUS < PITCH_RECT.left:
            if GOAL_LEFT_RECT.top <= by <= GOAL_LEFT_RECT.bottom:
                # Ball entered through the left goal opening — CACCIA!
                return self._goal_in_left(team_a, team_b, ball)
            else:
                # Ball crossed the left edge outside the goal opening — missed shot
                # (The wall bounce in ball.update should prevent this, but catch it as safety)
                return self._missed_shot_left(team_a, team_b, ball)

        # Check right side — ball has crossed the right pitch edge
        if bx + BALL_RADIUS > PITCH_RECT.right:
            if GOAL_RIGHT_RECT.top <= by <= GOAL_RIGHT_RECT.bottom:
                # Ball entered through the right goal opening — CACCIA!
                return self._goal_in_right(team_a, team_b, ball)
            else:
                # Ball crossed the right edge outside the goal opening — missed shot
                return self._missed_shot_right(team_a, team_b, ball)

        return None

    def _goal_in_left(self, team_a, team_b, ball):
        """Ball entered the LEFT goal."""
        # The team attacking LEFT scores into the LEFT goal
        # Wait — in Calcio Storico, you score by putting the ball in the OPPONENT's goal
        # LEFT goal is defended by whoever is NOT attacking left
        # If team_a.attacking_right = True, team_a defends the LEFT goal
        # So the team that scored is the one attacking LEFT (i.e., not attacking right)
        if team_a.attacking_right:
            scoring_team = team_b  # team_b attacks left, scored in left goal
            conceding_team = team_a
        else:
            scoring_team = team_a
            conceding_team = team_b

        return self._apply_caccia(scoring_team, conceding_team, ball)

    def _goal_in_right(self, team_a, team_b, ball):
        """Ball entered the RIGHT goal."""
        if team_a.attacking_right:
            scoring_team = team_a
            conceding_team = team_b
        else:
            scoring_team = team_b
            conceding_team = team_a

        return self._apply_caccia(scoring_team, conceding_team, ball)

    def _apply_caccia(self, scoring_team, conceding_team, ball):
        """Award 1 point. Trigger side switch."""
        scoring_team.score += CACCIA_POINTS
        ball.reset_to_center()

        if self.sound:
            self.sound.play("goal_scored")

        event = {
            "type": "caccia",
            "scoring_team": scoring_team,
            "conceding_team": conceding_team,
            "score_a": None,  # Will be filled by match_state
            "score_b": None,
        }
        self.last_event = event
        return event

    def _missed_shot_left(self, team_a, team_b, ball):
        """Ball went behind left goal line but missed the goal."""
        # Who was shooting toward the left goal? The team attacking left.
        if team_a.attacking_right:
            shooting_team = team_b  # attacking left
            opponent_team = team_a
        else:
            shooting_team = team_a
            opponent_team = team_b

        return self._apply_missed_shot(shooting_team, opponent_team, ball)

    def _missed_shot_right(self, team_a, team_b, ball):
        """Ball went behind right goal line but missed the goal."""
        if team_a.attacking_right:
            shooting_team = team_a
            opponent_team = team_b
        else:
            shooting_team = team_b
            opponent_team = team_a

        return self._apply_missed_shot(shooting_team, opponent_team, ball)

    def _apply_missed_shot(self, shooting_team, opponent_team, ball):
        """Award 0.5 points to the opponent. Reset ball."""
        opponent_team.score += MISSED_SHOT_PENALTY
        ball.reset_to_center()

        if self.sound:
            self.sound.play("missed_shot")

        event = {
            "type": "missed",
            "shooting_team": shooting_team,
            "opponent_team": opponent_team,
        }
        self.last_event = event
        return event
