"""Visual effects — multiple particle shapes, movement dust, ball trail, goal celebration."""

import pygame
import math
import random
from calico.constants import SCREEN_WIDTH, SCREEN_HEIGHT


class Particle:
    """A single particle with shape variety: circle, diamond, or line."""

    def __init__(self, x, y, vx, vy, color, lifetime, size=3, shape="circle"):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size
        self.shape = shape  # "circle", "diamond", or "line"

    def update(self, dt):
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.vx *= 0.95
        self.vy *= 0.95
        self.lifetime -= dt
        return self.lifetime > 0

    def draw(self, screen):
        alpha = max(0, self.lifetime / self.max_lifetime)
        size = max(1, int(self.size * alpha))
        r = min(255, int(self.color[0] * alpha + 100 * (1 - alpha)))
        g = min(255, int(self.color[1] * alpha + 80 * (1 - alpha)))
        b = min(255, int(self.color[2] * alpha + 60 * (1 - alpha)))
        color = (r, g, b)
        ix, iy = int(self.x), int(self.y)

        if self.shape == "diamond":
            points = [
                (ix, iy - size),
                (ix + size, iy),
                (ix, iy + size),
                (ix - size, iy),
            ]
            pygame.draw.polygon(screen, color, points)
        elif self.shape == "line":
            # Short line in velocity direction
            if abs(self.vx) > 0.01 or abs(self.vy) > 0.01:
                length = size * 2
                mag = max(0.01, math.sqrt(self.vx ** 2 + self.vy ** 2))
                dx = self.vx / mag * length
                dy = self.vy / mag * length
                pygame.draw.line(screen, color, (ix, iy),
                                 (int(ix + dx), int(iy + dy)), max(1, size // 2))
            else:
                pygame.draw.circle(screen, color, (ix, iy), size)
        else:
            pygame.draw.circle(screen, color, (ix, iy), size)


class EffectsSystem:
    """Manages visual effects: hit sparks, dust, ball trail, goal celebration, screen flash."""

    def __init__(self):
        self.particles = []
        # Screen flash state
        self.flash_color = None
        self.flash_timer = 0.0
        self.flash_duration = 0.0

    def spawn_hit_effect(self, x, y, hit_type="punch"):
        """Spawn diamond-shaped particles at a hit location."""
        num = 8 if hit_type == "punch" else 12
        color = (255, 200, 50) if hit_type == "punch" else (255, 150, 50)
        shapes = ["diamond", "diamond", "circle"]
        for _ in range(num):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(1, 4)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            lifetime = random.uniform(0.2, 0.5)
            size = random.randint(2, 4)
            shape = random.choice(shapes)
            self.particles.append(Particle(x, y, vx, vy, color, lifetime, size, shape))

    def spawn_dust(self, x, y):
        """Spawn a small dust cloud (for tackles etc.)."""
        shapes = ["circle", "circle", "diamond"]
        for _ in range(4):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(0.5, 2)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            color = (200, 180, 140)
            lifetime = random.uniform(0.3, 0.6)
            shape = random.choice(shapes)
            self.particles.append(Particle(x, y, vx, vy, color, lifetime, 2, shape))

    def spawn_movement_dust(self, x, y):
        """Spawn 1-2 tiny sand particles behind a moving player."""
        for _ in range(random.randint(1, 2)):
            vx = random.uniform(-0.3, 0.3)
            vy = random.uniform(-0.2, 0.2)
            color = random.choice([(210, 190, 150), (195, 175, 135), (220, 200, 160)])
            lifetime = random.uniform(0.15, 0.35)
            self.particles.append(Particle(x, y, vx, vy, color, lifetime, 2, "circle"))

    def spawn_ball_trail(self, x, y):
        """Spawn a single small fading dot at ball position (trail effect)."""
        color = (255, 240, 100)
        self.particles.append(Particle(x, y, 0, 0, color, 0.2, 2, "circle"))

    def spawn_goal_celebration(self, x, y, team_color):
        """Burst of 30+ particles in team colors for goal celebration."""
        for _ in range(35):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 7)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            # Mix team color with gold/white
            colors = [
                team_color,
                team_color,
                (255, 220, 50),
                (255, 255, 200),
            ]
            color = random.choice(colors)
            lifetime = random.uniform(0.8, 1.5)
            size = random.randint(2, 5)
            shape = random.choice(["diamond", "circle", "line"])
            self.particles.append(Particle(x, y, vx, vy, color, lifetime, size, shape))

    def trigger_flash(self, color, duration=0.3):
        """Trigger a brief full-screen color flash."""
        self.flash_color = color
        self.flash_timer = duration
        self.flash_duration = duration

    def update(self, dt):
        """Update all particles and flash timer."""
        self.particles = [p for p in self.particles if p.update(dt)]

        if self.flash_timer > 0:
            self.flash_timer -= dt
            if self.flash_timer < 0:
                self.flash_timer = 0

    def draw(self, screen):
        """Draw all active particles."""
        for p in self.particles:
            p.draw(screen)

    def draw_flash(self, screen):
        """Draw the screen flash overlay (call after everything else)."""
        if self.flash_timer > 0 and self.flash_color is not None:
            alpha = int(120 * (self.flash_timer / max(0.01, self.flash_duration)))
            flash_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            flash_surf.fill(self.flash_color)
            flash_surf.set_alpha(alpha)
            screen.blit(flash_surf, (0, 0))
