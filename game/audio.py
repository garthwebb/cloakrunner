"""Sound and music playback. All assets are CC0 (Kenney.nl sound packs;
music by Juhani Junkala and SketchyLogic via OpenGameArt) — see
assets/CREDITS.md. Run scripts/fetch_audio.sh to (re)download them.

Everything degrades gracefully: if the mixer fails or files are missing,
every call is a no-op so the game still runs silent.
"""
import os
import random

import pygame

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "assets")
SOUND_DIR = os.path.join(ASSETS, "sounds")
MUSIC_DIR = os.path.join(ASSETS, "music")

# per-level music tracks, indexed by level number
LEVEL_TRACKS = ["forest", "jungle", "water", "city",
                "factory", "caves", "bunker"]

VOLUMES = {
    "shoot": 0.35, "kick": 0.7, "sweep": 0.8, "jump": 0.4, "djump": 0.4,
    "slide": 0.55, "hurt": 0.9, "died": 0.9, "pickup": 0.6,
    "limit_ready": 0.7, "limit": 0.9, "clank_light": 0.5, "clank_med": 0.55,
    "clank_heavy": 0.6, "explode": 0.55, "explode_big": 1.0,
    "brain_hum": 0.4, "level_start": 0.6, "level_clear": 0.7,
}
MUSIC_VOLUME = 0.45


class Audio:
    def __init__(self):
        self.ok = False
        self.sounds = {}          # base name -> [Sound, ...] variants
        self.hum_channel = None
        self.current_track = None
        try:
            pygame.mixer.init()
        except pygame.error:
            return
        self.ok = True
        if os.path.isdir(SOUND_DIR):
            for fname in sorted(os.listdir(SOUND_DIR)):
                stem, ext = os.path.splitext(fname)
                if ext not in (".ogg", ".wav"):
                    continue
                base = stem.rsplit("_", 1)[0] if stem[-1:].isdigit() else stem
                try:
                    snd = pygame.mixer.Sound(os.path.join(SOUND_DIR, fname))
                except pygame.error:
                    continue
                snd.set_volume(VOLUMES.get(base, 0.6))
                self.sounds.setdefault(base, []).append(snd)

    def play(self, name):
        variants = self.sounds.get(name)
        if variants:
            random.choice(variants).play()

    # --- the Machine Brain's processing hum (looped) ----------------------
    def start_hum(self):
        variants = self.sounds.get("brain_hum")
        if variants and self.hum_channel is None:
            self.hum_channel = variants[0].play(loops=-1)

    def stop_hum(self):
        if self.hum_channel is not None:
            self.hum_channel.stop()
            self.hum_channel = None

    # --- music -------------------------------------------------------------
    def music(self, track):
        """Play a looping music track by name ('menu', 'forest', ...)."""
        if not self.ok or track == self.current_track:
            return
        for ext in (".ogg", ".mp3"):
            path = os.path.join(MUSIC_DIR, track + ext)
            if os.path.isfile(path):
                try:
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.set_volume(MUSIC_VOLUME)
                    pygame.mixer.music.play(loops=-1, fade_ms=600)
                    self.current_track = track
                except pygame.error:
                    pass
                return

    def level_music(self, index):
        self.music(LEVEL_TRACKS[min(index, len(LEVEL_TRACKS) - 1)])

    def stop_music(self, fade_ms=800):
        if self.ok:
            pygame.mixer.music.fadeout(fade_ms)
            self.current_track = None

    def pause_all(self):
        if self.ok:
            pygame.mixer.music.pause()
            pygame.mixer.pause()

    def resume_all(self):
        if self.ok:
            pygame.mixer.music.unpause()
            pygame.mixer.unpause()
