"""Top-level game orchestrator. Owns the display, clock, and state machine."""

import pygame
from calico.constants import SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE


class Game:
    """Main game class that manages the game loop and state transitions."""

    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Game settings (persists across state transitions)
        self.settings = {
            "match_duration": 180,    # seconds
            "difficulty": "normal",   # "easy", "normal", "hard"
        }

        # Import states here to avoid circular imports
        from calico.states.menu_state import MenuState
        from calico.states.team_select_state import TeamSelectState
        from calico.states.match_state import MatchState
        from calico.states.goal_state import GoalState
        from calico.states.results_state import ResultsState
        from calico.states.tutorial_state import TutorialState
        from calico.states.settings_state import SettingsState

        self.states = {
            "menu": MenuState(self),
            "tutorial": TutorialState(self),
            "settings": SettingsState(self),
            "team_select": TeamSelectState(self),
            "match": MatchState(self),
            "goal": GoalState(self),
            "results": ResultsState(self),
        }
        self.current_state = None
        self.change_state("menu")

    def change_state(self, new_state_name: str, **kwargs):
        """Transition to a new game state."""
        if self.current_state is not None:
            self.current_state.exit()
        self.current_state = self.states[new_state_name]
        self.current_state.enter(**kwargs)

    def run(self):
        """Main game loop."""
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0  # seconds

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return
                self.current_state.handle_event(event)

            self.current_state.update(dt)
            self.current_state.draw(self.screen)
            pygame.display.flip()

    def quit(self):
        """Stop the game loop."""
        self.running = False
