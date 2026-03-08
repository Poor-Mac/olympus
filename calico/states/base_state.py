"""Abstract base class for all game states."""

from abc import ABC, abstractmethod
import pygame


class BaseState(ABC):
    """Abstract base for all game states."""

    def __init__(self, game):
        self.game = game

    def enter(self, **kwargs):
        """Called when this state becomes active. Override to initialize."""
        pass

    def exit(self):
        """Called when leaving this state. Override to clean up."""
        pass

    @abstractmethod
    def handle_event(self, event: pygame.event.Event):
        """Handle a single pygame event."""
        ...

    @abstractmethod
    def update(self, dt: float):
        """Update game logic. dt is seconds since last frame."""
        ...

    @abstractmethod
    def draw(self, screen: pygame.Surface):
        """Draw the state to the screen."""
        ...
