"""Particles, explosion rings and the limit-break wave visual."""
import math
import random

import pygame

from . import settings as S


class Effects:
    def __init__(self):
        self.particles = []   # [x, y, vx, vy, life, max_life, size, color, gravity]
        self.rings = []       # [x, y, radius, max_radius, color, width]

    def sparks(self, x, y, color, n=8, speed=260):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            v = random.uniform(0.3, 1.0) * speed
            life = random.uniform(0.2, 0.5)
            self.particles.append(
                [x, y, math.cos(a) * v, math.sin(a) * v - 60,
                 life, life, random.uniform(2, 4), color, True])

    def debris(self, x, y, color, n=14):
        for _ in range(n):
            a = random.uniform(-math.pi, 0)
            v = random.uniform(120, 420)
            life = random.uniform(0.4, 0.9)
            self.particles.append(
                [x, y, math.cos(a) * v, math.sin(a) * v,
                 life, life, random.uniform(2, 5), color, True])

    def explosion(self, x, y, radius, color=(255, 160, 70)):
        self.rings.append([x, y, 6, radius, color, 6])
        self.sparks(x, y, color, n=18, speed=radius * 3.2)
        self.sparks(x, y, (255, 230, 160), n=8, speed=radius * 1.8)

    def limit_wave(self, x, y):
        for r, col in ((760, S.LIMIT_COL), (560, (255, 240, 190)), (360, S.WHITE)):
            self.rings.append([x, y, 10, r, col, 10])
        self.sparks(x, y, S.LIMIT_COL, n=40, speed=700)

    def update(self, dt):
        alive = []
        for p in self.particles:
            p[4] -= dt
            if p[4] <= 0:
                continue
            if p[8]:
                p[3] += 1400 * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            alive.append(p)
        self.particles = alive
        rings = []
        for r in self.rings:
            r[2] += (r[3] * 3.2) * dt
            if r[2] < r[3]:
                rings.append(r)
        self.rings = rings

    def draw(self, surf, cam_x):
        for x, y, _, _, life, max_life, size, color, _ in self.particles:
            k = life / max_life
            s = max(1, int(size * k))
            pygame.draw.rect(surf, color, (int(x - cam_x - s / 2), int(y - s / 2), s, s))
        for x, y, radius, max_radius, color, width in self.rings:
            k = 1.0 - radius / max_radius
            w = max(1, int(width * k))
            pygame.draw.circle(surf, color, (int(x - cam_x), int(y)), int(radius), w)
