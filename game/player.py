"""The hero: last human alive. Runs, jumps, double-jump flips, crouches,
slides, shoots (forward or straight up), kicks, sweeps, and unleashes the
limit break. Position (x, y) is the feet midpoint so height changes keep the
feet planted."""
import math

import pygame

from . import settings as S
from .projectiles import Bullet

STAND_W, STAND_H = 30, 58
CROUCH_H = 38
SLIDE_W, SLIDE_H = 44, 28


class Player:
    def __init__(self, x, ground_y):
        self.x = float(x)
        self.y = float(ground_y)
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.on_ground = True
        self.jumps_used = 0
        self.crouching = False
        self.sliding = False
        self.slide_timer = 0.0
        self.slide_dir = 1
        self.aim_up = False
        self.drop_timer = 0.0        # ignore one-way platforms briefly (down+jump)
        self.shoot_cd = 0.0
        self.kick_timer = 0.0
        self.flip_timer = -1.0       # >=0 while the double-jump flip animates
        self.hurt_timer = 0.0
        self.health = S.MAX_HEALTH
        self.limit = 0.0
        self.anim_t = 0.0
        self.prev_bottom = self.y

    # --- geometry -------------------------------------------------------
    @property
    def size(self):
        if self.sliding:
            return SLIDE_W, SLIDE_H
        if self.crouching:
            return STAND_W, CROUCH_H
        return STAND_W, STAND_H

    @property
    def rect(self):
        w, h = self.size
        return pygame.Rect(int(self.x - w / 2), int(self.y - h), w, h)

    def gun_muzzle(self):
        """World position the gun fires from, plus the shot direction."""
        w, h = self.size
        if self.aim_up and not self.sliding:
            return (self.x + self.facing * 5, self.y - h - 8), (0, -1)
        return (self.x + self.facing * (w / 2 + 10), self.y - h * 0.6), (self.facing, 0)

    # --- edge-triggered actions (called from the event loop) -------------
    def jump(self):
        """Returns the sound cue name for what happened, or None."""
        if self.crouching and self.on_ground and not self.sliding:
            # down+jump drops through one-way platforms
            self.drop_timer = 0.22
            return None
        if self.on_ground or self.sliding:
            self.vy = S.JUMP_VEL
            self.on_ground = False
            self.jumps_used = 1
            self.sliding = False   # slide-jump keeps momentum via vx
            return "jump"
        if self.jumps_used < 2:
            self.vy = S.DJUMP_VEL
            self.jumps_used = 2
            self.flip_timer = 0.0
            return "djump"
        return None

    def try_slide(self):
        """Down pressed: slide if running fast on the ground, else crouch is
        handled by the held key in update()."""
        if self.on_ground and not self.sliding and abs(self.vx) > S.RUN_SPEED * 0.75:
            self.sliding = True
            self.slide_timer = S.SLIDE_TIME
            self.slide_dir = 1 if self.vx > 0 else -1
            return True
        return False

    def kick(self):
        """Returns (hit_rect, damage, is_sweep) or None if mid-kick already."""
        if self.kick_timer > 0:
            return None
        self.kick_timer = S.KICK_TIME
        w, h = self.size
        if self.sliding:
            r = pygame.Rect(int(self.x - S.SWEEP_RANGE), int(self.y - 44),
                            S.SWEEP_RANGE * 2, 48)
            return r, S.SWEEP_DAMAGE, True
        front = self.x + self.facing * (w / 2)
        r = pygame.Rect(int(min(front, front + self.facing * 42)),
                        int(self.y - h * 0.85), 42, int(h * 0.8))
        return r, S.KICK_DAMAGE, False

    def shoot(self):
        """Returns a Bullet or None (cooldown / mid-kick)."""
        if self.shoot_cd > 0 or self.kick_timer > 0:
            return None
        self.shoot_cd = S.SHOOT_CD
        (mx, my), (dx, dy) = self.gun_muzzle()
        return Bullet(mx, my, dx * S.BULLET_SPEED, dy * S.BULLET_SPEED, "player")

    def use_limit(self):
        if self.limit >= S.LIMIT_MAX:
            self.limit = 0.0
            return True
        return False

    def add_charge(self, amount):
        """Returns True when this charge fills the gauge."""
        was = self.limit
        self.limit = min(S.LIMIT_MAX, self.limit + amount)
        return was < S.LIMIT_MAX <= self.limit

    def hurt(self, from_x=None):
        if self.hurt_timer > 0:
            return False
        self.health -= 1
        self.hurt_timer = S.HURT_TIME
        self.sliding = False
        kb = 1 if (from_x is None or self.x >= from_x) else -1
        self.vx = kb * 260
        if self.on_ground:
            self.vy = -320
            self.on_ground = False
        return True

    # --- per-frame update -------------------------------------------------
    def update(self, dt, inp, level):
        self.anim_t += dt
        self.shoot_cd = max(0.0, self.shoot_cd - dt)
        self.kick_timer = max(0.0, self.kick_timer - dt)
        self.hurt_timer = max(0.0, self.hurt_timer - dt)
        self.drop_timer = max(0.0, self.drop_timer - dt)
        if self.flip_timer >= 0:
            self.flip_timer += dt
            if self.flip_timer >= S.FLIP_TIME:
                self.flip_timer = -1.0
        self.aim_up = inp.up

        if self.sliding:
            self.slide_timer -= dt
            k = max(0.0, self.slide_timer / S.SLIDE_TIME)
            self.vx = self.slide_dir * S.SLIDE_SPEED * (0.35 + 0.65 * k)
            self.facing = self.slide_dir
            if self.slide_timer <= 0 or not self.on_ground:
                self.sliding = False
        else:
            self.crouching = inp.down and self.on_ground
            direction = (1 if inp.right else 0) - (1 if inp.left else 0)
            if self.hurt_timer > S.HURT_TIME - 0.25:
                pass  # brief knockback: keep hurt velocity
            elif direction:
                self.facing = direction
                self.vx = direction * (S.CROUCH_SPEED if self.crouching else S.RUN_SPEED)
            else:
                self.vx = 0.0

        self.vy = min(S.MAX_FALL, self.vy + S.GRAVITY * dt)
        self.x += self.vx * dt
        self.x = S.clamp(self.x, STAND_W / 2, level.width - STAND_W / 2)
        self.prev_bottom = self.y
        self.y += self.vy * dt

        self.on_ground = False
        me = self.rect
        for plat, is_ground in level.platforms:
            if not is_ground and self.drop_timer > 0:
                continue
            if (self.vy >= 0 and self.prev_bottom <= plat.top + 12
                    and self.y >= plat.top
                    and me.right > plat.left and me.left < plat.right):
                self.y = float(plat.top)
                self.vy = 0.0
                self.on_ground = True
                self.jumps_used = 0
                break

    # --- drawing ----------------------------------------------------------
    def draw(self, surf, cam_x):
        if self.hurt_timer > 0 and int(self.hurt_timer * 12) % 2 == 0:
            return  # blink while invulnerable
        w, h = self.size
        pad = 26
        sw, sh = w + pad * 2, h + pad
        sprite = pygame.Surface((sw, sh), pygame.SRCALPHA)
        # local coords: feet at (sw/2, sh - 4)
        fx, fy = sw / 2, sh - 4
        self._draw_body(sprite, fx, fy, w, h)
        if self.flip_timer >= 0:
            angle = self.facing * -360 * (self.flip_timer / S.FLIP_TIME)
            sprite = pygame.transform.rotate(sprite, angle)
        cx = int(self.x - cam_x)
        cy = int(self.y - h / 2)
        surf.blit(sprite, sprite.get_rect(center=(cx, cy - (pad - 4) // 2 + 2)))

    def _draw_body(self, s, fx, fy, w, h):
        f = self.facing
        speed = abs(self.vx)
        run = self.on_ground and speed > 40 and not self.sliding

        if self.sliding:
            self._draw_slide(s, fx, fy, f)
            return

        top = fy - h
        hip = fy - h * 0.42
        shoulder_y = top + 14

        # cloak (drawn first, behind the body), fluttering with speed
        amp = 2.0 + min(speed / 55.0, 6.0)
        t = self.anim_t * 13
        pts = [(fx - f * 3, shoulder_y),
               (fx - f * (12 + amp), shoulder_y + 12 + math.sin(t) * amp * 0.5),
               (fx - f * (18 + amp * 1.6), hip + 4 + math.sin(t + 1.4) * amp),
               (fx - f * (10 + amp), fy - 12 + math.sin(t + 2.7) * amp * 0.8),
               (fx - f * 4, hip)]
        pygame.draw.polygon(s, S.CLOAK_COL, pts)
        pygame.draw.lines(s, S.CLOAK_DARK, False, pts, 2)

        # legs
        leg_col = (58, 62, 74)
        if run:
            sw_ = math.sin(self.anim_t * 13) * 10
            pygame.draw.line(s, leg_col, (fx, hip), (fx + sw_, fy), 5)
            pygame.draw.line(s, leg_col, (fx, hip), (fx - sw_, fy), 5)
        elif not self.on_ground:
            pygame.draw.line(s, leg_col, (fx, hip), (fx + f * 7, fy - 6), 5)
            pygame.draw.line(s, leg_col, (fx, hip), (fx - f * 5, fy - 2), 5)
        elif self.crouching:
            pygame.draw.line(s, leg_col, (fx, hip), (fx + f * 9, fy), 5)
            pygame.draw.line(s, leg_col, (fx, hip), (fx - f * 6, fy), 5)
        else:
            pygame.draw.line(s, leg_col, (fx - 4, hip), (fx - 4, fy), 5)
            pygame.draw.line(s, leg_col, (fx + 4, hip), (fx + 4, fy), 5)

        # torso
        torso = pygame.Rect(0, 0, 16, int(hip - shoulder_y) + 4)
        torso.midbottom = (int(fx), int(hip) + 2)
        pygame.draw.rect(s, (74, 80, 96), torso, border_radius=4)
        pygame.draw.rect(s, (96, 104, 122), torso.inflate(-8, -8), border_radius=3)

        # head + hood
        head = (fx + f * 2, shoulder_y - 7)
        pygame.draw.circle(s, S.SKIN_COL, (int(head[0]), int(head[1])), 7)
        pygame.draw.circle(s, S.CLOAK_COL, (int(head[0] - f * 2), int(head[1] - 1)), 8,
                           draw_top_left=True, draw_top_right=True,
                           draw_bottom_left=(f > 0), draw_bottom_right=(f < 0))
        pygame.draw.circle(s, S.BLACK, (int(head[0] + f * 3), int(head[1])), 1)

        # gun (and kicking leg overrides the arm pose)
        gun_col = (40, 42, 50)
        if self.kick_timer > 0:
            k = 1 - self.kick_timer / S.KICK_TIME
            ext = 10 + 16 * math.sin(k * math.pi)
            pygame.draw.line(s, leg_col, (fx, hip),
                             (fx + f * ext, hip - 4), 6)
            pygame.draw.circle(s, (200, 205, 215), (int(fx + f * ext), int(hip - 4)), 4)
        elif self.aim_up:
            pygame.draw.line(s, gun_col, (fx + f * 4, shoulder_y + 6),
                             (fx + f * 5, shoulder_y - 14), 5)
        else:
            arm_y = shoulder_y + 8
            pygame.draw.line(s, gun_col, (fx, arm_y), (fx + f * 15, arm_y), 5)
            pygame.draw.line(s, gun_col, (fx + f * 12, arm_y), (fx + f * 12, arm_y + 5), 3)

    def _draw_slide(self, s, fx, fy, f):
        t = self.anim_t * 16
        body_y = fy - 12
        # trailing cloak streams behind the slide
        pts = [(fx - f * 8, body_y - 8),
               (fx - f * 26, body_y - 6 + math.sin(t) * 3),
               (fx - f * 34, body_y + 2 + math.sin(t + 1.5) * 3),
               (fx - f * 20, body_y + 8)]
        pygame.draw.polygon(s, S.CLOAK_COL, pts)
        body = pygame.Rect(0, 0, 34, 14)
        body.center = (int(fx + f * 2), int(body_y))
        pygame.draw.rect(s, (74, 80, 96), body, border_radius=6)
        pygame.draw.line(s, (58, 62, 74), (fx + f * 12, body_y + 2),
                         (fx + f * 22, fy - 2), 5)
        head = (fx + f * 14, body_y - 8)
        pygame.draw.circle(s, S.SKIN_COL, (int(head[0]), int(head[1])), 6)
        pygame.draw.circle(s, S.CLOAK_COL, (int(head[0] - f * 2), int(head[1] - 2)), 7,
                           draw_top_left=True, draw_top_right=True)
