"""HUD: health bars, limit-break gauge, level banner, and text helpers."""
import math

import pygame

from . import settings as S

_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key not in _fonts:
        _fonts[key] = pygame.font.SysFont("menlo,monaco,couriernew", size, bold=bold)
    return _fonts[key]


def text(surf, s, size, pos, color=S.WHITE, center=False, bold=False):
    fnt = font(size, bold)
    img = fnt.render(s, True, color)
    r = img.get_rect()
    if center:
        r.center = pos
    else:
        r.topleft = pos
    shadow = fnt.render(s, True, S.BLACK)
    surf.blit(shadow, r.move(1, 2))
    surf.blit(img, r)
    return r


def draw_hud(surf, player, level_name, kills, t):
    # health bars
    text(surf, "HULL", 14, (24, 18), S.UI_DIM, bold=True)
    for i in range(S.MAX_HEALTH):
        r = pygame.Rect(24 + i * 62, 38, 56, 16)
        pygame.draw.rect(surf, (30, 34, 40), r, border_radius=4)
        if i < player.health:
            pygame.draw.rect(surf, S.HEALTH_COL, r.inflate(-4, -4), border_radius=3)
        else:
            pygame.draw.rect(surf, (70, 40, 40), r.inflate(-4, -4), border_radius=3)

    # limit break gauge
    text(surf, "LIMIT", 14, (24, 64), S.UI_DIM, bold=True)
    bar = pygame.Rect(24, 84, 180, 12)
    pygame.draw.rect(surf, (30, 34, 40), bar, border_radius=4)
    frac = player.limit / S.LIMIT_MAX
    if frac > 0:
        fill = bar.inflate(-4, -4)
        fill.width = max(2, int((bar.width - 4) * frac))
        col = S.LIMIT_COL if frac >= 1 else (170, 140, 70)
        if frac >= 1 and int(t * 4) % 2:
            col = S.WHITE
        pygame.draw.rect(surf, col, fill, border_radius=3)
    if frac >= 1:
        text(surf, "READY! [L]", 13, (212, 82), S.LIMIT_COL, bold=True)

    text(surf, level_name, 16, (S.WIDTH // 2, 24), S.UI_DIM, center=True, bold=True)
    text(surf, f"SCRAPPED {kills}", 14, (S.WIDTH - 150, 18), S.UI_DIM, bold=True)


def draw_center_panel(surf, lines, t=0.0):
    """Dim the screen and print centered lines: (string, size, color)."""
    shade = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
    shade.fill((8, 8, 14, 190))
    surf.blit(shade, (0, 0))
    total = sum(size + 18 for _, size, _ in lines)
    y = S.HEIGHT // 2 - total // 2
    for s, size, color in lines:
        text(surf, s, size, (S.WIDTH // 2, y + size // 2), color, center=True,
             bold=size > 20)
        y += size + 18
