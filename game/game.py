"""Main game loop, states, combat resolution and rendering."""
import math
import random

import pygame

from . import hud
from . import settings as S
from .audio import Audio
from .effects import Effects
from .enemies import MachineBrain
from .level import Level
from .player import Player
from .projectiles import Grenade, Pickup

MENU, INTRO, PLAYING, PAUSED, LEVEL_DONE, GAME_OVER, VICTORY = range(7)

STORY = [
    "Humanity is gone. The machines saw to that.",
    "You are the last. A cloak, a gun, and a long road east —",
    "down to the cave bunker where the Machine Brain waits.",
]

CONTROLS = [
    "MOVE  A/D or Arrows      JUMP  Space (again mid-air to flip)",
    "CROUCH  S/Down    SLIDE  S while running    DROP  S + Space",
    "SHOOT  J (hold Up to aim skyward)    KICK  K (kick mid-slide to sweep)",
    "LIMIT BREAK  L when the gauge is full    PAUSE  Esc",
]


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT))
        pygame.display.set_caption("CLOAKRUNNER — Last Human Standing")
        self.clock = pygame.time.Clock()
        self.state = MENU
        self.t = 0.0
        self.level_index = 0
        self.kills = 0
        self.limit_carry = 0.0
        self.shake_t = 0.0
        self.audio = Audio()
        self.start_level(0)
        self.audio.music("menu")

    # --- setup ------------------------------------------------------------
    def start_level(self, index):
        self.level_index = index
        self.level = Level(index)
        self.player = Player(120, self.level.ground_y)
        self.player.limit = self.limit_carry
        self.enemies = self.level.make_enemies()
        self.boss = None
        if self.level.is_boss:
            self.boss = MachineBrain(self.level.width - 420, self.level.ground_y)
            self.enemies.append(self.boss)
        self.player_shots = []
        self.enemy_shots = []
        self.grenades = []
        self.pickups = []
        self.effects = Effects()
        self.cam_x = 0.0
        self.level_kills = 0
        self.audio.stop_hum()

    # --- main loop ----------------------------------------------------------
    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(S.FPS) / 1000.0, 1 / 30)
            self.t += dt
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                elif ev.type == pygame.KEYDOWN:
                    if not self.handle_key(ev.key):
                        running = False
            if self.state == PLAYING:
                keys = pygame.key.get_pressed()
                inp = S.Input(
                    left=keys[pygame.K_LEFT] or keys[pygame.K_a],
                    right=keys[pygame.K_RIGHT] or keys[pygame.K_d],
                    up=keys[pygame.K_UP] or keys[pygame.K_w],
                    down=keys[pygame.K_DOWN] or keys[pygame.K_s],
                    shoot=keys[pygame.K_j] or keys[pygame.K_f])
                self.update_playing(dt, inp)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    def handle_key(self, key):
        """Edge-triggered input; returns False to quit the game."""
        if self.state == MENU:
            if key == pygame.K_ESCAPE:
                return False
            if key == pygame.K_RETURN:
                self.audio.play("level_start")
                self.state = INTRO
        elif self.state == INTRO:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self.audio.level_music(self.level_index)
                self.state = PLAYING
        elif self.state == PLAYING:
            if key == pygame.K_ESCAPE:
                self.audio.pause_all()
                self.state = PAUSED
            elif key in (pygame.K_SPACE,):
                self.audio.play(self.player.jump())
            elif key in (pygame.K_w, pygame.K_UP):
                # Up doubles as jump for arrow players unless aiming while shooting
                if not (pygame.key.get_pressed()[pygame.K_j]
                        or pygame.key.get_pressed()[pygame.K_f]):
                    self.audio.play(self.player.jump())
            elif key in (pygame.K_s, pygame.K_DOWN):
                if self.player.try_slide():
                    self.audio.play("slide")
            elif key in (pygame.K_k, pygame.K_g, pygame.K_x):
                self.do_kick()
            elif key in (pygame.K_l, pygame.K_h, pygame.K_c):
                self.do_limit_break()
        elif self.state == PAUSED:
            if key == pygame.K_ESCAPE:
                self.audio.resume_all()
                self.state = PLAYING
            elif key == pygame.K_q:
                return False
        elif self.state == LEVEL_DONE:
            if key == pygame.K_RETURN:
                self.limit_carry = self.player.limit
                self.start_level(self.level_index + 1)
                self.audio.play("level_start")
                self.state = INTRO
        elif self.state == GAME_OVER:
            if key == pygame.K_RETURN:
                self.limit_carry = 0.0
                self.start_level(self.level_index)
                self.audio.play("level_start")
                self.state = INTRO
            elif key == pygame.K_ESCAPE:
                return False
        elif self.state == VICTORY:
            if key == pygame.K_RETURN:
                self.limit_carry = 0.0
                self.kills = 0
                self.start_level(0)
                self.audio.music("menu")
                self.state = MENU
            elif key == pygame.K_ESCAPE:
                return False
        return True

    # --- combat helpers -----------------------------------------------------
    def hurt_player(self, from_x=None):
        if self.player.hurt(from_x):
            self.effects.sparks(self.player.x, self.player.y - 30, (255, 90, 70), n=14)
            self.shake_t = 0.3
            if self.player.health <= 0:
                self.audio.play("died")
                self.audio.stop_music()
                self.audio.stop_hum()
                self.state = GAME_OVER
            else:
                self.audio.play("hurt")

    def charge(self, amount):
        if self.player.add_charge(amount):
            self.audio.play("limit_ready")

    def damage_enemy(self, enemy, dmg, from_x=None):
        if enemy.dead:
            return
        if enemy.hit(dmg, from_x):
            self.on_enemy_destroyed(enemy)
        else:
            self.effects.sparks(enemy.x, enemy.rect.centery, (255, 200, 120), n=5)
            self.audio.play(enemy.CLANK)

    def on_enemy_destroyed(self, enemy):
        self.kills += 1
        self.level_kills += 1
        self.charge(enemy.CHARGE)
        cx, cy = enemy.x, enemy.rect.centery
        self.effects.explosion(cx, cy, 46)
        self.effects.debris(cx, cy, (140, 145, 155))
        self.shake_t = max(self.shake_t, 0.12)
        if isinstance(enemy, MachineBrain):
            self.effects.explosion(cx, cy, 160, (200, 120, 255))
            self.effects.limit_wave(cx, cy)
            self.level.exit_open = True
            self.shake_t = 0.8
            self.audio.play("explode_big")
            self.audio.stop_hum()
        else:
            self.audio.play("explode")
            if random.random() < S.DROP_CHANCE:
                self.pickups.append(Pickup(cx, self.level.ground_y - 22))

    def do_kick(self):
        result = self.player.kick()
        if not result:
            return
        hit_rect, dmg, is_sweep = result
        self.audio.play("sweep" if is_sweep else "kick")
        landed = False
        for e in self.enemies:
            if not e.dead and hit_rect.colliderect(e.rect):
                self.damage_enemy(e, dmg, self.player.x)
                landed = True
                if not is_sweep:
                    break  # a normal kick connects with one target
        if is_sweep:
            self.effects.sparks(self.player.x, self.player.y - 14,
                                (200, 220, 255), n=16, speed=380)
        if landed:
            self.charge(2)

    def do_limit_break(self):
        if not self.player.use_limit():
            return
        self.audio.play("limit")
        px, py = self.player.x, self.player.y - 30
        self.effects.limit_wave(px, py)
        self.shake_t = 0.5
        view = pygame.Rect(int(self.cam_x) - 60, 0, S.WIDTH + 120, S.HEIGHT)
        for e in self.enemies:
            if not e.dead and view.colliderect(e.rect):
                self.damage_enemy(e, S.LIMIT_DAMAGE)
        self.enemy_shots.clear()  # the wave also wipes incoming fire

    def explode(self, x, y, radius):
        self.effects.explosion(x, y, radius)
        self.audio.play("explode")
        self.shake_t = max(self.shake_t, 0.25)
        pr = self.player.rect
        if math.hypot(pr.centerx - x, pr.centery - y) < radius + pr.w / 2:
            self.hurt_player(x)

    # --- per-frame update -----------------------------------------------------
    def update_playing(self, dt, inp):
        self.shake_t = max(0.0, self.shake_t - dt)
        self.player.update(dt, inp, self.level)

        if inp.shoot:
            shot = self.player.shoot()
            if shot:
                self.player_shots.append(shot)
                self.audio.play("shoot")
                (mx, my), _ = self.player.gun_muzzle()
                self.effects.sparks(mx, my, S.PLAYER_BULLET_COL, n=2, speed=120)

        if self.boss and not self.boss.engaged \
                and self.player.x > self.level.width - 1150:
            self.boss.engaged = True
            self.audio.start_hum()  # the Brain's processing loop

        for e in self.enemies:
            if not e.dead:
                e.update(dt, self)
        self.enemies = [e for e in self.enemies if not e.dead]

        # player bullets vs enemies
        for b in self.player_shots:
            if not b.update(dt):
                continue
            for e in self.enemies:
                if b.life > 0 and b.rect.colliderect(e.rect):
                    b.life = 0
                    self.damage_enemy(e, 1, b.x)
                    break
        self.player_shots = [b for b in self.player_shots if b.life > 0]

        # enemy fire vs player
        pr = self.player.rect
        for b in self.enemy_shots:
            if b.update(dt) and b.rect.colliderect(pr):
                b.life = 0
                self.hurt_player(b.x)
        self.enemy_shots = [b for b in self.enemy_shots if b.life > 0]

        for g in self.grenades:
            if not g.update(dt, self.level.ground_y) and g.exploded:
                self.explode(g.x, g.y, Grenade.RADIUS)
        self.grenades = [g for g in self.grenades if not g.exploded]

        for p in self.pickups[:]:
            if not p.update(dt):
                self.pickups.remove(p)
            elif p.rect.colliderect(pr) and self.player.health < S.MAX_HEALTH:
                self.player.health += 1
                self.pickups.remove(p)
                self.audio.play("pickup")
                self.effects.sparks(p.x, p.y, S.HEALTH_COL, n=10)

        self.effects.update(dt)

        # horizontal-only camera
        target = self.player.x - S.WIDTH * 0.45
        self.cam_x = S.clamp(target, 0, self.level.width - S.WIDTH)

        if self.level.exit_open and pr.colliderect(self.level.exit_rect):
            self.audio.play("level_clear")
            if self.level_index + 1 >= len(S.LEVELS):
                self.audio.music("victory")
                self.state = VICTORY
            else:
                self.audio.stop_music()
                self.state = LEVEL_DONE

    # --- rendering --------------------------------------------------------------
    def draw(self):
        surf = self.screen
        self.level.draw_background(surf, self.cam_x, self.t)
        cam = self.cam_x
        if self.shake_t > 0:
            cam += random.uniform(-1, 1) * self.shake_t * 26
            # vertical shake via a tiny blit offset would drift HUD; keep x-only
        self.level.draw_terrain(surf, cam)
        self.level.draw_exit(surf, cam, self.t)
        for p in self.pickups:
            p.draw(surf, cam)
        for e in self.enemies:
            e.draw(surf, cam)
        for g in self.grenades:
            g.draw(surf, cam)
        for b in self.enemy_shots:
            b.draw(surf, cam)
        for b in self.player_shots:
            b.draw(surf, cam)
        self.player.draw(surf, cam)
        self.effects.draw(surf, cam)
        hud.draw_hud(surf, self.player,
                     f"{self.level_index + 1}. {self.level.spec['name'].upper()}",
                     self.kills, self.t)

        if self.state == MENU:
            lines = [("CLOAKRUNNER", 54, S.LIMIT_COL),
                     ("Last Human Standing", 20, S.UI_DIM), ("", 8, S.WHITE)]
            lines += [(s, 16, S.WHITE) for s in STORY] + [("", 8, S.WHITE)]
            lines += [(s, 14, S.UI_DIM) for s in CONTROLS] + [("", 8, S.WHITE)]
            lines += [("Press ENTER to begin", 20,
                       S.WHITE if int(self.t * 2) % 2 else S.UI_DIM)]
            hud.draw_center_panel(surf, lines)
        elif self.state == INTRO:
            spec = self.level.spec
            hud.draw_center_panel(surf, [
                (f"LEVEL {self.level_index + 1}", 18, S.UI_DIM),
                (spec["name"].upper(), 40, S.WHITE),
                ("", 6, S.WHITE),
                (spec["blurb"], 16, S.UI_DIM),
                ("", 6, S.WHITE),
                ("ENTER to drop in", 18, S.LIMIT_COL)])
        elif self.state == PAUSED:
            hud.draw_center_panel(surf, [
                ("PAUSED", 40, S.WHITE),
                ("Esc to resume — Q to quit", 16, S.UI_DIM)])
        elif self.state == LEVEL_DONE:
            hud.draw_center_panel(surf, [
                ("SECTOR CLEARED", 40, S.HEALTH_COL),
                (f"Robots scrapped here: {self.level_kills}", 16, S.UI_DIM),
                ("ENTER to push on", 18, S.LIMIT_COL)])
        elif self.state == GAME_OVER:
            hud.draw_center_panel(surf, [
                ("SIGNAL LOST", 44, (255, 80, 70)),
                ("The machines close in over your body...", 16, S.UI_DIM),
                ("but you are not done. ENTER to retry — Esc to quit", 16, S.WHITE)])
        elif self.state == VICTORY:
            hud.draw_center_panel(surf, [
                ("THE BRAIN IS SILENT", 44, S.LIMIT_COL),
                ("", 6, S.WHITE),
                ("Across the dead cities, every red eye goes dark.", 16, S.WHITE),
                ("One human was enough.", 16, S.WHITE),
                ("", 6, S.WHITE),
                (f"Total robots scrapped: {self.kills}", 16, S.UI_DIM),
                ("ENTER for title — Esc to quit", 16, S.UI_DIM)])
