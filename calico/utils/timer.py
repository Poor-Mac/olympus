"""Timer utility for cooldowns and countdowns."""


class Timer:
    """A simple countdown timer."""

    def __init__(self, duration: float = 0.0):
        self.duration = duration
        self.remaining = 0.0

    def start(self, duration: float = None):
        """Start the timer. Uses the stored duration if none provided."""
        if duration is not None:
            self.duration = duration
        self.remaining = self.duration

    def update(self, dt: float) -> bool:
        """Tick the timer. Returns True if the timer just expired this frame."""
        if self.remaining <= 0:
            return False
        self.remaining -= dt
        if self.remaining <= 0:
            self.remaining = 0
            return True
        return False

    @property
    def active(self) -> bool:
        """Is the timer still counting down?"""
        return self.remaining > 0

    @property
    def fraction(self) -> float:
        """How much of the timer is remaining (1.0 = full, 0.0 = expired)."""
        if self.duration <= 0:
            return 0.0
        return max(0.0, self.remaining / self.duration)
