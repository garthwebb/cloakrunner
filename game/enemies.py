"""Robot enemies. Roster escalates across the campaign:
scout (spindly) -> gunner -> spider (multi-legged) -> drone (flying)
-> brute (beefy, grenades) -> juggernaut (armored) -> the Machine Brain boss.

Enemies idle until the player is within WAKE_RANGE, then act. All enemy hits
cost the player exactly one health bar, so attacks carry no damage value.
"""
import math
import random

import pygame

from . import settings as S
from .projectiles import Bullet, Grenade

WAKE_RANGE = 920


def _flash(color, flash_t):
    return S.lerp_color(color, S.WHITE, 0.85) if flash_t > 0 else color


class Robot:
    W, H = 26, 48
    HP = 2
    SPEED = 90.0
    CHARGE = 8          # limit-break charge granted on destruction
    CLANK = "clank_light"  # hit-impact sound tier

    def __init__(self, x, ground_y):
        self.x = float(x)
        self.y = float(ground_y)   # feet position, like the player
        self.hp = self.HP
        self.facing = -1
        self.flash_t = 0.0
        self.attack_cd = random.uniform(0.5, 1.5)
        self.windup = -1.0         # >=0 while winding up a melee strike
        self.anim_t = random.uniform(0, 6)
        self.dead = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.W / 2), int(self.y - self.H), self.W, self.H)

    def awake(self, game):
        return abs(self.x - game.player.x) < WAKE_RANGE

    def hit(self, dmg, from_x=None):
        self.hp -= dmg
        self.flash_t = 0.12
        if self.hp <= 0:
            self.dead = True
        return self.dead

    def face_player(self, game):
        self.facing = 1 if game.player.x > self.x else -1

    def dist_to_player(self, game):
        return abs(game.player.x - self.x)

    def tick_timers(self, dt):
        self.anim_t += dt
        self.flash_t = max(0.0, self.flash_t - dt)
        self.attack_cd = max(0.0, self.attack_cd - dt)

    def walk_toward_player(self, dt, game, stop_at):
        if self.dist_to_player(game) > stop_at:
            self.x += self.facing * self.SPEED * dt
            self.x = S.clamp(self.x, 30, game.level.width - 30)

    def melee(self, dt, game, reach, windup_time=0.35, cooldown=1.3):
        """Shared windup->strike melee logic. Returns True at strike moment."""
        if self.windup >= 0:
            self.windup += dt
            if self.windup >= windup_time:
                self.windup = -1.0
                self.attack_cd = cooldown
                strike = pygame.Rect(0, 0, reach + 14, int(self.H * 0.9))
                if self.facing > 0:
                    strike.bottomleft = (int(self.x), int(self.y))
                else:
                    strike.bottomright = (int(self.x), int(self.y))
                if strike.colliderect(game.player.rect):
                    game.hurt_player(self.x)
                return True
        elif self.attack_cd <= 0 and self.dist_to_player(game) < reach:
            self.windup = 0.0
        return False

    def update(self, dt, game):
        raise NotImplementedError

    def draw(self, surf, cam_x):
        raise NotImplementedError


class Scout(Robot):
    """Spindly humanoid frame. Chases and punches."""
    HP = 2
    SPEED = 100.0
    CHARGE = 8

    def update(self, dt, game):
        self.tick_timers(dt)
        if not self.awake(game):
            return
        self.face_player(game)
        if self.windup < 0:
            self.walk_toward_player(dt, game, stop_at=34)
        self.melee(dt, game, reach=44)

    def draw(self, surf, cam_x):
        x, y = self.x - cam_x, self.y
        c = _flash((150, 154, 162), self.flash_t)
        dark = _flash((96, 100, 110), self.flash_t)
        f = self.facing
        sw = math.sin(self.anim_t * 11) * 7
        hip = y - 22
        pygame.draw.line(surf, c, (x, hip), (x + sw, y), 3)
        pygame.draw.line(surf, c, (x, hip), (x - sw, y), 3)
        pygame.draw.line(surf, dark, (x, hip), (x, y - 40), 4)           # spine
        punch = 16 if self.windup >= 0 else 8
        pygame.draw.line(surf, c, (x, y - 38), (x + f * punch, y - 34), 3)
        pygame.draw.line(surf, c, (x, y - 38), (x - f * 6, y - 30), 3)
        pygame.draw.circle(surf, dark, (int(x), int(y - 44)), 5)
        pygame.draw.circle(surf, (255, 60, 50), (int(x + f * 2), int(y - 44)), 2)


class Gunner(Robot):
    """Spindly frame with a rifle; fires three-round bursts."""
    HP = 3
    SPEED = 70.0
    CHARGE = 10

    def __init__(self, x, ground_y):
        super().__init__(x, ground_y)
        self.burst = 0
        self.burst_t = 0.0

    def update(self, dt, game):
        self.tick_timers(dt)
        if not self.awake(game):
            return
        self.face_player(game)
        self.walk_toward_player(dt, game, stop_at=380)
        if self.burst > 0:
            self.burst_t -= dt
            if self.burst_t <= 0:
                self.burst -= 1
                self.burst_t = 0.12
                py = game.player.rect.centery
                dy = S.clamp((py - (self.y - 34)) * 2.2, -160, 160)
                game.enemy_shots.append(
                    Bullet(self.x + self.facing * 18, self.y - 34,
                           self.facing * 430, dy, "bullet"))
        elif self.attack_cd <= 0 and self.dist_to_player(game) < 560:
            self.burst = 3
            self.burst_t = 0.0
            self.attack_cd = 2.2

    def draw(self, surf, cam_x):
        x, y = self.x - cam_x, self.y
        c = _flash((138, 146, 128), self.flash_t)
        dark = _flash((90, 98, 84), self.flash_t)
        f = self.facing
        sw = math.sin(self.anim_t * 9) * 5
        hip = y - 22
        pygame.draw.line(surf, c, (x, hip), (x + sw, y), 3)
        pygame.draw.line(surf, c, (x, hip), (x - sw, y), 3)
        pygame.draw.line(surf, dark, (x, hip), (x, y - 40), 5)
        pygame.draw.line(surf, (50, 52, 56), (x - f * 4, y - 34), (x + f * 20, y - 35), 4)
        pygame.draw.circle(surf, dark, (int(x), int(y - 45)), 5)
        pygame.draw.circle(surf, (255, 160, 40), (int(x + f * 2), int(y - 45)), 2)


class Spider(Robot):
    """Low multi-legged crawler; lunges at the player."""
    W, H = 46, 26
    HP = 3
    SPEED = 150.0
    CHARGE = 10
    CLANK = "clank_med"

    def __init__(self, x, ground_y):
        super().__init__(x, ground_y)
        self.lunging = False
        self.vy = 0.0

    def update(self, dt, game):
        self.tick_timers(dt)
        if self.lunging:
            self.vy += S.GRAVITY * dt
            self.x += self.facing * 330 * dt
            self.y += self.vy * dt
            if self.y >= game.level.ground_y:
                self.y = game.level.ground_y
                self.lunging = False
                self.attack_cd = 1.6
            elif self.rect.colliderect(game.player.rect):
                game.hurt_player(self.x)
            return
        if not self.awake(game):
            return
        self.face_player(game)
        self.walk_toward_player(dt, game, stop_at=50)
        if self.attack_cd <= 0 and self.dist_to_player(game) < 190:
            self.lunging = True
            self.vy = -520.0

    def draw(self, surf, cam_x):
        x, y = self.x - cam_x, self.y
        c = _flash((120, 108, 130), self.flash_t)
        dark = _flash((78, 68, 88), self.flash_t)
        body = pygame.Rect(0, 0, 40, 16)
        body.midbottom = (int(x), int(y - 8))
        for i in range(3):  # three leg pairs
            ph = self.anim_t * 14 + i * 2.1
            lx = x - 14 + i * 14
            spread = 10 + math.sin(ph) * 5
            pygame.draw.line(surf, c, (lx, y - 14), (lx - spread, y), 3)
            pygame.draw.line(surf, c, (lx, y - 14), (lx + spread, y), 3)
        pygame.draw.ellipse(surf, dark, body)
        pygame.draw.ellipse(surf, c, body.inflate(-10, -6))
        ey = int(y - 16)
        for dx in (-6, 0, 6):
            pygame.draw.circle(surf, (255, 70, 60), (int(x + dx + self.facing * 4), ey), 2)


class Drone(Robot):
    """Flying robot; hovers on a sine wave and fires energy bolts."""
    W, H = 36, 22
    HP = 2
    SPEED = 120.0
    CHARGE = 10
    CLANK = "clank_med"

    def __init__(self, x, ground_y):
        super().__init__(x, ground_y)
        self.alt = ground_y - random.uniform(180, 300)
        self.y = self.alt

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.W / 2), int(self.y - self.H / 2),
                           self.W, self.H)

    def update(self, dt, game):
        self.tick_timers(dt)
        if not self.awake(game):
            return
        self.face_player(game)
        self.y = self.alt + math.sin(self.anim_t * 2.2) * 26
        if self.dist_to_player(game) > 240:
            self.x += self.facing * self.SPEED * dt
        if self.attack_cd <= 0 and self.dist_to_player(game) < 620:
            self.attack_cd = 1.9
            pr = game.player.rect
            dx, dy = pr.centerx - self.x, pr.centery - self.y
            d = math.hypot(dx, dy) or 1.0
            game.enemy_shots.append(
                Bullet(self.x, self.y + 10, dx / d * 300, dy / d * 300, "energy"))

    def draw(self, surf, cam_x):
        x, y = int(self.x - cam_x), int(self.y)
        c = _flash((110, 118, 132), self.flash_t)
        pygame.draw.ellipse(surf, c, (x - 18, y - 8, 36, 16))
        pygame.draw.ellipse(surf, _flash((70, 76, 88), self.flash_t),
                            (x - 12, y - 4, 24, 10))
        blade = math.sin(self.anim_t * 40) * 14
        pygame.draw.line(surf, (200, 205, 215), (x - blade, y - 10), (x + blade, y - 10), 2)
        pygame.draw.circle(surf, S.ENERGY_COL, (x, y + 6), 4)
        pygame.draw.circle(surf, (255, 70, 60), (x + self.facing * 10, y), 2)


class Brute(Robot):
    """Beefy frame: lobs grenades at range, pounds up close."""
    W, H = 40, 56
    HP = 6
    SPEED = 55.0
    CHARGE = 16
    CLANK = "clank_heavy"

    def update(self, dt, game):
        self.tick_timers(dt)
        if not self.awake(game):
            return
        self.face_player(game)
        if self.windup < 0:
            self.walk_toward_player(dt, game, stop_at=48)
        if self.melee(dt, game, reach=58, windup_time=0.45, cooldown=1.6):
            return
        d = self.dist_to_player(game)
        if self.attack_cd <= 0 and 180 < d < 560:
            self.attack_cd = 2.6
            flight = 0.9
            vx = (game.player.x - self.x) / flight
            game.grenades.append(Grenade(self.x, self.y - 44, vx, -430))

    def draw(self, surf, cam_x):
        x, y = self.x - cam_x, self.y
        c = _flash((104, 96, 90), self.flash_t)
        dark = _flash((70, 64, 60), self.flash_t)
        f = self.facing
        sw = math.sin(self.anim_t * 6) * 5
        pygame.draw.line(surf, dark, (x - 8, y - 24), (x - 8 + sw, y), 7)
        pygame.draw.line(surf, dark, (x + 8, y - 24), (x + 8 - sw, y), 7)
        body = pygame.Rect(0, 0, 34, 30)
        body.midbottom = (int(x), int(y - 20))
        pygame.draw.rect(surf, c, body, border_radius=6)
        pygame.draw.rect(surf, dark, body.inflate(-14, -12), border_radius=4)
        for sx in (-1, 1):  # shoulder pads
            pygame.draw.rect(surf, dark, (x + sx * 17 - 5, y - 52, 10, 12), border_radius=3)
        punch = 22 if self.windup >= 0 else 10
        pygame.draw.line(surf, c, (x + f * 14, y - 44), (x + f * (14 + punch), y - 38), 6)
        pygame.draw.rect(surf, dark, (x - 7, y - 62, 14, 12), border_radius=3)
        pygame.draw.circle(surf, (255, 120, 40), (int(x + f * 3), int(y - 56)), 2)


class Juggernaut(Robot):
    """Full armored combat robot: energy cannon plus a heavy kick."""
    W, H = 48, 66
    HP = 12
    SPEED = 45.0
    CHARGE = 24
    CLANK = "clank_heavy"

    def update(self, dt, game):
        self.tick_timers(dt)
        if not self.awake(game):
            return
        self.face_player(game)
        if self.windup < 0:
            self.walk_toward_player(dt, game, stop_at=56)
        if self.melee(dt, game, reach=66, windup_time=0.5, cooldown=1.8):
            return
        d = self.dist_to_player(game)
        if self.attack_cd <= 0 and d > 150:
            self.attack_cd = 2.4
            pr = game.player.rect
            dx, dy = pr.centerx - self.x, pr.centery - (self.y - 46)
            dist = math.hypot(dx, dy) or 1.0
            game.enemy_shots.append(
                Bullet(self.x + self.facing * 24, self.y - 46,
                       dx / dist * 300, dy / dist * 300, "energy"))

    def draw(self, surf, cam_x):
        x, y = self.x - cam_x, self.y
        c = _flash((96, 104, 118), self.flash_t)
        dark = _flash((58, 64, 76), self.flash_t)
        glow = (140, 120, 255)
        f = self.facing
        sw = math.sin(self.anim_t * 5) * 4
        pygame.draw.line(surf, dark, (x - 10, y - 28), (x - 10 + sw, y), 9)
        pygame.draw.line(surf, dark, (x + 10, y - 28), (x + 10 - sw, y), 9)
        body = pygame.Rect(0, 0, 42, 38)
        body.midbottom = (int(x), int(y - 22))
        pygame.draw.rect(surf, c, body, border_radius=5)
        for i in range(3):  # armor plating lines
            ly = body.top + 8 + i * 10
            pygame.draw.line(surf, dark, (body.left + 4, ly), (body.right - 4, ly), 2)
        pygame.draw.circle(surf, glow, (int(x), int(y - 40)), 5)  # power core
        pygame.draw.rect(surf, dark, (x + f * 16 - 4, y - 52, 26 if f > 0 else 26, 9))
        pygame.draw.circle(surf, glow, (int(x + f * 34), int(y - 48)), 3)  # cannon tip
        pygame.draw.rect(surf, dark, (x - 9, y - 72, 18, 14), border_radius=4)
        pygame.draw.rect(surf, (255, 70, 60), (x - 5 + f * 3, y - 68, 8, 3))


class MachineBrain(Robot):
    """The final boss: an armored brain-core that hovers over its bunker
    arena cycling three attacks — radial energy bursts, aimed triple shots,
    and spawning scout reinforcements."""
    W, H = 120, 120
    HP = 60
    CHARGE = 0
    CLANK = "clank_heavy"

    def __init__(self, x, ground_y):
        super().__init__(x, ground_y)
        self.home_y = ground_y - 240
        self.y = self.home_y
        self.phase_t = 0.0
        self.engaged = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 55), int(self.y - 55), 110, 110)

    def update(self, dt, game):
        self.tick_timers(dt)
        if not self.engaged:
            return
        self.phase_t += dt
        self.y = self.home_y + math.sin(self.anim_t * 1.4) * 34
        self.face_player(game)
        # aggression scales as it takes damage
        rate = 2.2 if self.hp > self.HP * 0.5 else 1.5
        if self.attack_cd <= 0:
            self.attack_cd = rate
            phase = int(self.phase_t / rate) % 3
            if phase == 0:      # radial burst
                n = 10
                for i in range(n):
                    a = math.tau * i / n + self.anim_t
                    game.enemy_shots.append(Bullet(
                        self.x, self.y, math.cos(a) * 260, math.sin(a) * 260, "energy"))
            elif phase == 1:    # aimed triple spread
                pr = game.player.rect
                base = math.atan2(pr.centery - self.y, pr.centerx - self.x)
                for da in (-0.22, 0.0, 0.22):
                    a = base + da
                    game.enemy_shots.append(Bullet(
                        self.x, self.y, math.cos(a) * 340, math.sin(a) * 340, "energy"))
            else:               # reinforcements
                minions = [e for e in game.enemies if isinstance(e, Scout)]
                if len(minions) < 4:
                    for dx in (-260, 260):
                        game.enemies.append(Scout(self.x + dx, game.level.ground_y))

    def draw(self, surf, cam_x):
        x, y = int(self.x - cam_x), int(self.y)
        c = _flash((88, 74, 84), self.flash_t)
        dark = _flash((52, 42, 50), self.flash_t)
        # support cables swaying to the ceiling
        for i, dx in enumerate((-70, -25, 25, 70)):
            sway = math.sin(self.anim_t * 2 + i) * 8
            pygame.draw.line(surf, dark, (x + dx + sway, 0), (x + dx // 2, y - 40), 4)
        pygame.draw.circle(surf, dark, (x, y), 58)
        pygame.draw.circle(surf, c, (x, y), 52)
        # exposed brain-core
        pygame.draw.circle(surf, (196, 120, 150), (x, y), 30)
        for i in range(4):  # brain folds
            r = pygame.Rect(0, 0, 44 - i * 8, 40 - i * 8)
            r.center = (x, y)
            pygame.draw.arc(surf, (140, 70, 100), r, 0.4 + i, 2.6 + i, 3)
        pulse = 4 * (1 + math.sin(self.anim_t * 6))
        pygame.draw.circle(surf, S.ENERGY_COL, (x, y), int(34 + pulse), 2)
        # eye tracks the player
        pygame.draw.circle(surf, S.BLACK, (x + self.facing * 38, y + 12), 9)
        pygame.draw.circle(surf, (255, 60, 50), (x + self.facing * 40, y + 12), 4)
        if self.engaged:  # boss health bar
            frac = max(0.0, self.hp / self.HP)
            bw = 320
            bx = surf.get_width() // 2 - bw // 2
            pygame.draw.rect(surf, S.BLACK, (bx - 3, 37, bw + 6, 16), border_radius=4)
            pygame.draw.rect(surf, (255, 70, 60), (bx, 40, int(bw * frac), 10),
                             border_radius=3)


ENEMY_TYPES = {
    "scout": Scout,
    "gunner": Gunner,
    "spider": Spider,
    "drone": Drone,
    "brute": Brute,
    "juggernaut": Juggernaut,
}
