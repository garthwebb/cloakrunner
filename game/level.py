"""Level construction: ground, one-way platforms, enemy placement, the exit
portal, and procedurally generated themed backdrops with parallax layers."""
import math
import random

import pygame

from . import settings as S
from .enemies import ENEMY_TYPES


class Level:
    def __init__(self, index):
        self.index = index
        self.spec = S.LEVELS[index]
        self.theme = S.THEMES[self.spec["theme"]]
        self.width = self.spec["width"]
        self.ground_y = S.HEIGHT - S.GROUND_H
        self.is_boss = self.spec.get("boss", False)
        rng = random.Random(self.spec["seed"])

        # ground slab plus one-way floating platforms
        self.platforms = [(pygame.Rect(0, self.ground_y, self.width, S.GROUND_H), True)]
        x = 500
        layout_end = self.width - (1200 if self.is_boss else 500)
        while x < layout_end:
            if rng.random() < 0.75:
                w = rng.randint(130, 260)
                tier = rng.choice((110, 110, 230))   # tier 2 needs the double jump
                self.platforms.append(
                    (pygame.Rect(x, self.ground_y - tier, w, 18), False))
                if tier == 230 and rng.random() < 0.6:  # stepping stone below
                    self.platforms.append(
                        (pygame.Rect(x + rng.randint(-160, -60),
                                     self.ground_y - 110, 120, 18), False))
            x += rng.randint(320, 520)

        # enemy spawn plan: (type_name, x) — instantiated by Game
        self.spawn_plan = []
        names = [n for n, _ in self.spec["roster"]]
        weights = [w for _, w in self.spec["roster"]]
        stop = self.width - (1400 if self.is_boss else 400)
        for i in range(self.spec["count"]):
            ex = 700 + (stop - 700) * (i / max(1, self.spec["count"] - 1))
            ex += rng.uniform(-90, 90)
            self.spawn_plan.append((rng.choices(names, weights)[0], ex))

        self.exit_rect = pygame.Rect(self.width - 150, self.ground_y - 96, 60, 96)
        self.exit_open = not self.is_boss   # boss level: opens when the Brain dies

        self._build_sky()
        self._build_decorations(rng)

    def make_enemies(self):
        return [ENEMY_TYPES[name](x, self.ground_y) for name, x in self.spawn_plan]

    # --- backdrop ---------------------------------------------------------
    def _build_sky(self):
        top, bottom = self.theme["sky"]
        self.sky = pygame.Surface((S.WIDTH, S.HEIGHT))
        for y in range(0, S.HEIGHT, 4):
            self.sky.fill(S.lerp_color(top, bottom, y / S.HEIGHT),
                          (0, y, S.WIDTH, 4))

    def _layer_items(self, rng, factor, spacing, jitter):
        """Positions spread across the reduced parallax width of a layer."""
        span = S.WIDTH + (self.width - S.WIDTH) * factor
        xs, x = [], rng.randint(0, spacing)
        while x < span:
            xs.append(x + rng.randint(-jitter, jitter))
            x += spacing
        return xs

    def _build_decorations(self, rng):
        deco = self.theme["deco"]
        self.far_items = [(x, rng.uniform(0.6, 1.0), rng.random())
                          for x in self._layer_items(rng, 0.25, 190, 60)]
        self.mid_items = [(x, rng.uniform(0.7, 1.0), rng.random())
                          for x in self._layer_items(rng, 0.5, 260, 80)]
        self.deco_kind = deco

    def draw_background(self, surf, cam_x, t):
        surf.blit(self.sky, (0, 0))
        for x, size, v in self.far_items:
            self._deco(surf, x - cam_x * 0.25, size * 0.8, v, self.theme["far"], t)
        for x, size, v in self.mid_items:
            self._deco(surf, x - cam_x * 0.5, size, v, self.theme["mid"], t)
        if self.theme["ceiling"]:
            pygame.draw.rect(surf, self.theme["far"], (0, 0, S.WIDTH, 56))
            for i in range(0, S.WIDTH + 60, 60):
                drop = 20 + int(28 * abs(math.sin(i * 12.9898 + self.index)))
                pygame.draw.polygon(surf, self.theme["far"],
                                    [(i - 16, 56), (i + 16, 56), (i, 56 + drop)])

    def _deco(self, surf, sx, size, v, color, t):
        if sx < -300 or sx > S.WIDTH + 300:
            return
        gy = self.ground_y
        kind = self.deco_kind
        if kind == "trees":
            h = int(210 * size)
            pygame.draw.rect(surf, color, (sx - 6, gy - h, 12, h))
            pygame.draw.circle(surf, color, (int(sx), gy - h), int(52 * size))
            pygame.draw.circle(surf, color, (int(sx - 34 * size), gy - h + 26), int(38 * size))
            pygame.draw.circle(surf, color, (int(sx + 34 * size), gy - h + 26), int(38 * size))
        elif kind == "jungle":
            h = int(260 * size)
            pygame.draw.rect(surf, color, (sx - 5, gy - h, 10, h))
            for i in range(4):  # drooping fronds
                a = -0.5 - i * 0.55
                ex = sx + math.cos(a) * 70 * size
                ey = gy - h + abs(math.sin(a)) * 46 * size
                pygame.draw.line(surf, color, (sx, gy - h), (ex, ey), 6)
                pygame.draw.line(surf, color, (sx - (ex - sx), gy - h),
                                 (2 * sx - ex, ey), 6)
            if v > 0.6:  # hanging vine
                pygame.draw.line(surf, color, (sx + 30, gy - h + 10),
                                 (sx + 34, gy - h + 120 * size), 3)
        elif kind == "water":
            if v < 0.5:  # background pool with animated surface
                w = int(240 * size)
                pygame.draw.ellipse(surf, color, (sx - w // 2, gy - 26, w, 30))
                ry = gy - 22 + math.sin(t * 2 + sx) * 2
                pygame.draw.line(surf, S.lerp_color(color, S.WHITE, 0.3),
                                 (sx - w // 3, ry), (sx + w // 3, ry), 2)
            else:  # wrecked hull
                h = int(120 * size)
                pygame.draw.polygon(surf, color,
                                    [(sx - 70, gy), (sx - 40, gy - h),
                                     (sx + 30, gy - h + 20), (sx + 60, gy)])
        elif kind == "city":
            h = int(300 * size)
            w = int(90 * size) + 40
            pygame.draw.rect(surf, color, (sx - w // 2, gy - h, w, h))
            if v > 0.35:  # broken silhouette top
                pygame.draw.polygon(surf, self.sky.get_at((0, 10)),
                                    [(sx - w // 2, gy - h), (sx - w // 2 + 18, gy - h),
                                     (sx - w // 2, gy - h + 26)])
            win = S.lerp_color(color, (255, 220, 140), 0.25)
            for wy in range(gy - h + 16, gy - 20, 34):
                for wx in range(int(sx - w // 2) + 10, int(sx + w // 2) - 8, 22):
                    if (wx * 7 + wy * 13) % 5 == 0:
                        pygame.draw.rect(surf, win, (wx, wy, 8, 10))
        elif kind == "factory":
            if v < 0.5:  # smokestack with drifting smoke
                h = int(280 * size)
                pygame.draw.rect(surf, color, (sx - 16, gy - h, 32, h))
                for i in range(3):
                    puff = (t * 30 + i * 40 + sx) % 120
                    pygame.draw.circle(surf, S.lerp_color(color, S.WHITE, 0.18),
                                       (int(sx + puff * 0.3), int(gy - h - puff)),
                                       int(10 + puff * 0.16))
            else:  # gantry
                h = int(170 * size)
                pygame.draw.rect(surf, color, (sx - 90, gy - h, 180, 14))
                pygame.draw.rect(surf, color, (sx - 86, gy - h, 10, h))
                pygame.draw.rect(surf, color, (sx + 76, gy - h, 10, h))
        elif kind == "caves":
            h = int(190 * size)  # stalagmite
            pygame.draw.polygon(surf, color,
                                [(sx - 34 * size, gy), (sx, gy - h), (sx + 34 * size, gy)])
            if v > 0.6:  # glowing crystal
                pygame.draw.polygon(surf, (110, 90, 200),
                                    [(sx + 40, gy), (sx + 48, gy - 34 * size),
                                     (sx + 58, gy)])
        else:  # bunker
            h = int(200 * size)
            pygame.draw.rect(surf, color, (sx - 36, gy - h, 72, h))
            pygame.draw.line(surf, S.lerp_color(color, S.BLACK, 0.4),
                             (sx - 36, gy - h + 20), (sx + 36, gy - h + 20), 4)
            glow = (255, 80, 60) if int(t + v * 9) % 2 else (120, 40, 30)
            pygame.draw.circle(surf, glow, (int(sx), int(gy - h + 10)), 4)

    # --- foreground -------------------------------------------------------
    def draw_terrain(self, surf, cam_x):
        th = self.theme
        for rect, is_ground in self.platforms:
            r = rect.move(-int(cam_x), 0)
            if r.right < 0 or r.left > S.WIDTH:
                continue
            if is_ground:
                pygame.draw.rect(surf, th["ground"], r)
                pygame.draw.rect(surf, th["ground_top"], (r.x, r.y, r.w, 10))
            else:
                pygame.draw.rect(surf, th["platform"], r, border_radius=4)
                pygame.draw.rect(surf, th["ground_top"], (r.x, r.y, r.w, 5),
                                 border_radius=4)

    def draw_exit(self, surf, cam_x, t):
        if not self.exit_open:
            return
        r = self.exit_rect.move(-int(cam_x), 0)
        if r.right < 0 or r.left > S.WIDTH:
            return
        pulse = int(6 * (1 + math.sin(t * 5)))
        col = (120, 230, 200)
        pygame.draw.rect(surf, (30, 40, 44), r.inflate(16, 8), border_radius=8)
        pygame.draw.rect(surf, col, r.inflate(-pulse, -pulse), 3, border_radius=10)
        pygame.draw.rect(surf, S.lerp_color(col, S.BLACK, 0.6), r.inflate(-18, -18),
                         border_radius=8)
