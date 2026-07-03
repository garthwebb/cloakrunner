"""Bullets, energy balls, grenades and health-cell pickups."""
import math

import pygame

from . import settings as S


class Bullet:
    """Straight-line projectile. kind: 'player', 'bullet' (enemy), 'energy'."""

    def __init__(self, x, y, vx, vy, kind):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.kind = kind
        self.friendly = kind == "player"
        self.radius = 4 if kind != "energy" else 9
        self.life = 1.6 if kind != "energy" else 3.2
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        self.life -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        return self.life > 0

    @property
    def rect(self):
        r = self.radius
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def draw(self, surf, cam_x):
        px, py = int(self.x - cam_x), int(self.y)
        if self.kind == "player":
            ang = math.atan2(self.vy, self.vx)
            tail = (px - int(math.cos(ang) * 14), py - int(math.sin(ang) * 14))
            pygame.draw.line(surf, S.PLAYER_BULLET_COL, tail, (px, py), 4)
            pygame.draw.circle(surf, S.WHITE, (px, py), 3)
        elif self.kind == "energy":
            pulse = 2 * math.sin(self.t * 18)
            pygame.draw.circle(surf, (60, 40, 130), (px, py), int(self.radius + 3 + pulse))
            pygame.draw.circle(surf, S.ENERGY_COL, (px, py), self.radius)
            pygame.draw.circle(surf, S.WHITE, (px, py), 3)
        else:
            pygame.draw.circle(surf, S.ENEMY_BULLET_COL, (px, py), self.radius)
            pygame.draw.circle(surf, (255, 220, 200), (px, py), 2)


class Grenade:
    RADIUS = 78

    def __init__(self, x, y, vx, vy):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.t = 0.0
        self.exploded = False

    def update(self, dt, ground_y):
        """Returns True while airborne; sets .exploded when it lands or times out."""
        self.t += dt
        self.vy += S.GRAVITY * 0.85 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y >= ground_y - 6 or self.t > 2.6:
            self.exploded = True
            self.y = min(self.y, ground_y - 6)
            return False
        return True

    def draw(self, surf, cam_x):
        px, py = int(self.x - cam_x), int(self.y)
        pygame.draw.circle(surf, (70, 76, 70), (px, py), 7)
        blink = (255, 80, 60) if int(self.t * 8) % 2 else (120, 40, 30)
        pygame.draw.circle(surf, blink, (px, py - 2), 2)


class Pickup:
    """Health cell dropped by destroyed robots."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.t = 0.0

    def update(self, dt):
        self.t += dt
        return self.t < 12.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 10), int(self.y - 10), 20, 20)

    def draw(self, surf, cam_x):
        bob = math.sin(self.t * 4) * 4
        px, py = int(self.x - cam_x), int(self.y + bob)
        pulse = 1 + int(2 * (1 + math.sin(self.t * 6)))
        pygame.draw.circle(surf, (40, 90, 50), (px, py), 10 + pulse, 2)
        pygame.draw.rect(surf, S.HEALTH_COL, (px - 6, py - 6, 12, 12), border_radius=3)
        pygame.draw.line(surf, S.WHITE, (px - 3, py), (px + 3, py), 2)
        pygame.draw.line(surf, S.WHITE, (px, py - 3), (px, py + 3), 2)
