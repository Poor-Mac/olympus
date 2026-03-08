"""Team entity for Calcio Storico."""

import pygame
from calico.constants import (
    TEAM_COLORS, TEAM_SIZE, POSITION_DISTRIBUTION,
    FORMATION_ATTACKING_RIGHT,
    PITCH_X, PITCH_Y, PITCH_WIDTH, PITCH_HEIGHT,
)
from calico.entities.player import Player, Position


class Team:
    """Represents one of the four historic Florentine teams."""

    def __init__(self, team_id: str, attacking_right: bool):
        self.team_id = team_id
        self.colors = TEAM_COLORS[team_id]
        self.attacking_right = attacking_right
        self.score = 0.0
        self.players: list[Player] = []
        self._create_roster()

    @property
    def name(self) -> str:
        return self.colors["name"]

    @property
    def quarter(self) -> str:
        return self.colors["quarter"]

    @property
    def primary_color(self):
        return self.colors["primary"]

    @property
    def secondary_color(self):
        return self.colors["secondary"]

    def _create_roster(self):
        """Create 7 players with correct positions and formation coordinates."""
        self.players = []
        player_index = 0
        positions = self._get_formation_positions()

        for pos_name, count in POSITION_DISTRIBUTION.items():
            position = Position(pos_name)
            pos_coords = positions[pos_name]
            for i in range(count):
                x, y = pos_coords[i]
                player = Player(x, y, self.team_id, position, player_index)
                self.players.append(player)
                player_index += 1

    def _get_formation_positions(self) -> dict:
        """Return world-space positions for each role based on attacking direction."""
        result = {}
        for pos_name, frac_positions in FORMATION_ATTACKING_RIGHT.items():
            coords = []
            for fx, fy in frac_positions:
                if self.attacking_right:
                    world_x = PITCH_X + fx * PITCH_WIDTH
                else:
                    world_x = PITCH_X + (1.0 - fx) * PITCH_WIDTH
                world_y = PITCH_Y + fy * PITCH_HEIGHT
                coords.append((world_x, world_y))
            result[pos_name] = coords
        return result

    def swap_sides(self):
        """Mirror all home positions and flip attacking direction (called after a caccia)."""
        self.attacking_right = not self.attacking_right
        positions = self._get_formation_positions()
        idx = 0
        for pos_name, count in POSITION_DISTRIBUTION.items():
            pos_coords = positions[pos_name]
            for i in range(count):
                player = self.players[idx]
                x, y = pos_coords[i]
                player.home_pos = pygame.math.Vector2(x, y)
                idx += 1

    def reset_players(self):
        """Reset all players to their home positions."""
        for player in self.players:
            player.reset_to_home()

    @property
    def goalkeeper(self) -> Player:
        """The datore indietro."""
        for p in self.players:
            if p.position == Position.DATORE_INDIETRO:
                return p
        return self.players[0]

    def get_players_by_position(self, position: Position) -> list[Player]:
        """Get all players with a specific position."""
        return [p for p in self.players if p.position == position]
