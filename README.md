# CLOAKRUNNER — Last Human Standing

A side-scrolling run-and-gun platformer for macOS, written in Python with
pygame-ce. Humanity has fallen to the machines. One cloaked survivor fights
east through seven sectors — forest, jungle, drowned coast, dead city,
factory, caves — down to the bunker where the Machine Brain waits.

## Run it

```sh
python3 -m venv .venv          # first time only
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

## Controls

| Action | Keys |
| --- | --- |
| Move | A / D or ← / → |
| Jump | Space (or W / ↑) |
| Double jump (with flip) | Jump again in mid-air |
| Crouch (slow walk) | hold S / ↓ |
| Slide | tap S / ↓ while running |
| Drop through platform | crouch + jump |
| Shoot | hold J (or F) |
| Aim straight up | hold ↑ / W while shooting |
| Kick | K (or G / X) |
| Sweep kick (hits a crowd) | kick while sliding |
| Limit break | L (or H / C) when the gauge is full |
| Pause | Esc |

## Mechanics

- **Health** — three bars. Any hit costs one bar. Destroyed robots
  sometimes drop a health cell.
- **Limit break** — destroying robots charges the gauge; at full charge,
  unleash a wave that devastates everything on screen and wipes incoming fire.
- **Robots** — scouts (spindly punchers), gunners (rifle bursts), spiders
  (multi-legged lungers), drones (flying, energy bolts), brutes (grenades and
  haymakers), juggernauts (armored, energy cannon), and the Machine Brain
  itself: radial bursts, aimed volleys, and scout reinforcements.

## Audio

All sound effects and music are CC0 (public domain): sound effects from
[Kenney.nl](https://kenney.nl/assets) packs; music by Juhani Junkala and
SketchyLogic via [OpenGameArt](https://opengameart.org). Full list in
[assets/CREDITS.md](assets/CREDITS.md). Each level has its own theme track,
robots clank in three weight tiers when hit, and the Machine Brain emits a
processing hum once engaged. If the audio files are missing, re-fetch them:

```sh
sh scripts/fetch_audio.sh
```

## Development

```sh
.venv/bin/python tests/smoke_test.py   # headless full-game exercise
```
