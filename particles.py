"""Простая система частиц для украшения часов."""
import random
import math
import pygame


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "size", "color")

    def __init__(self, x, y, color, speed_range=(0.6, 2.2), life_range=(0.6, 1.4), size_range=(2, 5)):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(*speed_range)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 0.4
        self.max_life = random.uniform(*life_range)
        self.life = self.max_life
        self.size = random.uniform(*size_range)
        self.color = color

    def update(self, dt):
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.vy += 0.03 * dt * 60  # лёгкая гравитация
        self.life -= dt

    def alive(self):
        return self.life > 0

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = max(0, min(255, int(255 * (self.life / self.max_life))))
        r, g, b = self.color[:3]
        s = max(1, int(self.size))
        particle_surf = pygame.Surface((s * 2, s * 2), pygame.SRCALPHA)
        pygame.draw.circle(particle_surf, (r, g, b, alpha), (s, s), s)
        surface.blit(particle_surf, (self.x - s, self.y - s))


class ParticleSystem:
    def __init__(self):
        self.particles = []

    def burst(self, x, y, color, count=18, **kwargs):
        for _ in range(count):
            self.particles.append(Particle(x, y, color, **kwargs))

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.alive()]

    def draw(self, surface):
        for p in self.particles:
            p.draw(surface)

    def clear(self):
        self.particles.clear()
