"""Global constants, tuning values, level themes and level specs."""
from dataclasses import dataclass

WIDTH, HEIGHT = 1280, 720
FPS = 60

GRAVITY = 2300.0
MAX_FALL = 1400.0
GROUND_H = 84          # thickness of the ground slab at the bottom of the screen

# --- player tuning ---
RUN_SPEED = 330.0
CROUCH_SPEED = 115.0
JUMP_VEL = -800.0
DJUMP_VEL = -730.0
SLIDE_SPEED = 580.0
SLIDE_TIME = 0.55
FLIP_TIME = 0.5        # duration of the double-jump flip animation
SHOOT_CD = 0.16
BULLET_SPEED = 900.0
KICK_TIME = 0.28
KICK_DAMAGE = 2
SWEEP_DAMAGE = 2
SWEEP_RANGE = 110      # half-width of the slide-kick sweep
MAX_HEALTH = 3
HURT_TIME = 1.1        # invulnerability window after taking a hit
LIMIT_MAX = 100.0
LIMIT_DAMAGE = 12
DROP_CHANCE = 0.18     # chance a destroyed robot drops a health cell

WHITE = (240, 244, 248)
BLACK = (12, 12, 16)
UI_DIM = (150, 155, 165)
HEALTH_COL = (90, 220, 110)
LIMIT_COL = (255, 190, 60)
PLAYER_BULLET_COL = (255, 235, 140)
ENEMY_BULLET_COL = (255, 110, 90)
ENERGY_COL = (140, 120, 255)
CLOAK_COL = (150, 42, 48)
CLOAK_DARK = (104, 28, 34)
SKIN_COL = (222, 178, 140)

THEMES = [
    dict(name="forest",
         sky=((110, 168, 198), (206, 228, 206)), far=(40, 74, 56), mid=(56, 100, 68),
         ground=(72, 54, 40), ground_top=(92, 124, 62), platform=(98, 76, 54),
         deco="trees", ceiling=False),
    dict(name="jungle",
         sky=((52, 108, 88), (150, 192, 136)), far=(26, 62, 44), mid=(38, 86, 56),
         ground=(58, 46, 34), ground_top=(64, 110, 52), platform=(82, 66, 46),
         deco="jungle", ceiling=False),
    dict(name="water",
         sky=((72, 122, 172), (176, 214, 222)), far=(46, 84, 118), mid=(60, 110, 146),
         ground=(150, 132, 96), ground_top=(172, 156, 116), platform=(120, 106, 82),
         deco="water", ceiling=False),
    dict(name="city",
         sky=((58, 58, 92), (188, 122, 108)), far=(40, 40, 62), mid=(56, 56, 84),
         ground=(74, 74, 84), ground_top=(96, 96, 108), platform=(88, 88, 100),
         deco="city", ceiling=False),
    dict(name="factory",
         sky=((66, 56, 56), (150, 112, 86)), far=(52, 44, 44), mid=(72, 60, 58),
         ground=(66, 60, 62), ground_top=(104, 92, 86), platform=(96, 84, 78),
         deco="factory", ceiling=False),
    dict(name="caves",
         sky=((18, 16, 28), (44, 38, 58)), far=(34, 30, 48), mid=(50, 44, 68),
         ground=(58, 52, 74), ground_top=(84, 76, 106), platform=(72, 64, 92),
         deco="caves", ceiling=True),
    dict(name="bunker",
         sky=((22, 12, 16), (56, 26, 30)), far=(44, 24, 28), mid=(64, 34, 38),
         ground=(70, 46, 50), ground_top=(110, 66, 66), platform=(94, 58, 60),
         deco="bunker", ceiling=True),
]

LEVELS = [
    dict(name="Forest Outskirts", theme=0, width=4200, count=14, seed=11,
         roster=[("scout", 1.0)],
         blurb="They burned the towns first. The forest still hides you. Run east."),
    dict(name="Deep Jungle", theme=1, width=4600, count=17, seed=22,
         roster=[("scout", 0.55), ("gunner", 0.45)],
         blurb="Patrols in the canopy. The spindly ones have learned to carry rifles."),
    dict(name="Drowned Coast", theme=2, width=4800, count=19, seed=33,
         roster=[("gunner", 0.4), ("spider", 0.4), ("scout", 0.2)],
         blurb="The sea took the lowlands. Crawlers nest in the wrecks along the shore."),
    dict(name="Dead City", theme=3, width=5200, count=22, seed=44,
         roster=[("spider", 0.3), ("drone", 0.3), ("gunner", 0.4)],
         blurb="Eight million lived here. Now only drones patrol the empty streets."),
    dict(name="The Forgeworks", theme=4, width=5400, count=24, seed=55,
         roster=[("drone", 0.3), ("brute", 0.4), ("gunner", 0.3)],
         blurb="The factory that builds them, still running. Heavier frames walk the line."),
    dict(name="Hollow Caves", theme=5, width=5600, count=26, seed=66,
         roster=[("brute", 0.3), ("spider", 0.3), ("juggernaut", 0.2), ("drone", 0.2)],
         blurb="Below the forge, the tunnels drop into dark. Its bodyguard waits down here."),
    dict(name="The Brain Bunker", theme=6, width=4400, count=14, seed=77, boss=True,
         roster=[("juggernaut", 0.4), ("drone", 0.3), ("brute", 0.3)],
         blurb="The Machine Brain. End of the line — for it, or for you."),
]


@dataclass
class Input:
    """Held-key state sampled once per frame; edge-triggered actions call
    Player methods directly from the event loop."""
    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    shoot: bool = False


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
