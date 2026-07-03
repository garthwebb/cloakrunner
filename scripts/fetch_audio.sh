#!/bin/sh
# Downloads all game audio from free, CC0 (public domain) sources and
# installs it under assets/. Safe to re-run; downloads are cached.
#
# Sources:
#   - Kenney.nl sound packs (CC0): sci-fi-sounds, impact-sounds,
#     digital-audio, interface-sounds
#   - OpenGameArt (CC0 music):
#       "5 Chiptunes (Action)" by Juhani Junkala
#       "NES Shooter Music (5 tracks, 3 jingles)" by SketchyLogic
set -e
cd "$(dirname "$0")/.."
DL=assets/_downloads
mkdir -p "$DL" assets/sounds assets/music

kenney() {
    if [ ! -f "$DL/$1.zip" ]; then
        echo "downloading kenney $1..."
        url=$(curl -sL "https://kenney.nl/assets/$1" \
              | grep -oE "https://kenney.nl/media/pages/assets/$1/[a-z0-9-]+/kenney_$1\.zip" \
              | head -1)
        [ -n "$url" ] || { echo "could not find zip link for $1" >&2; exit 1; }
        curl -sL "$url" -o "$DL/$1.zip"
    fi
    mkdir -p "$DL/$1"
    unzip -qo "$DL/$1.zip" -d "$DL/$1"
}

kenney sci-fi-sounds
kenney impact-sounds
kenney digital-audio
kenney interface-sounds

snd() { cp "$DL/$1/Audio/$2" "assets/sounds/$3"; }

# player
snd sci-fi-sounds laserRetro_000.ogg shoot_0.ogg
snd sci-fi-sounds laserRetro_001.ogg shoot_1.ogg
snd sci-fi-sounds laserRetro_002.ogg shoot_2.ogg
snd impact-sounds impactPunch_medium_000.ogg kick_0.ogg
snd impact-sounds impactPunch_medium_001.ogg kick_1.ogg
snd impact-sounds impactPunch_heavy_001.ogg sweep.ogg
snd digital-audio phaseJump1.ogg jump.ogg
snd digital-audio phaserUp2.ogg djump.ogg
snd impact-sounds footstep_concrete_000.ogg slide.ogg
snd impact-sounds impactPunch_heavy_004.ogg hurt.ogg
snd digital-audio lowDown.ogg died.ogg
snd digital-audio powerUp4.ogg pickup.ogg
snd digital-audio powerUp8.ogg limit_ready.ogg
snd sci-fi-sounds forceField_000.ogg limit.ogg
# robots: clank tiers (light -> spindly, med -> spider/drone, heavy -> armored)
snd impact-sounds impactMetal_light_001.ogg clank_light_0.ogg
snd impact-sounds impactMetal_light_002.ogg clank_light_1.ogg
snd impact-sounds impactMetal_medium_000.ogg clank_med_0.ogg
snd impact-sounds impactMetal_medium_002.ogg clank_med_1.ogg
snd impact-sounds impactPlate_heavy_000.ogg clank_heavy_0.ogg
snd impact-sounds impactPlate_heavy_002.ogg clank_heavy_1.ogg
snd sci-fi-sounds explosionCrunch_000.ogg explode_0.ogg
snd sci-fi-sounds explosionCrunch_001.ogg explode_1.ogg
snd sci-fi-sounds explosionCrunch_002.ogg explode_2.ogg
snd sci-fi-sounds lowFrequency_explosion_000.ogg explode_big.ogg
snd sci-fi-sounds computerNoise_000.ogg brain_hum.ogg
# level transitions
snd sci-fi-sounds doorOpen_001.ogg level_start.ogg
snd interface-sounds confirmation_002.ogg level_clear.ogg

# music (OpenGameArt, CC0)
oga() {
    if [ ! -f "assets/music/$2" ]; then
        echo "downloading music $2..."
        curl -sL "https://opengameart.org/sites/default/files/$1" -o "assets/music/$2"
    fi
}
oga "title%20screen.mp3" menu.mp3       # Juhani Junkala
oga "level1.mp3"         forest.mp3     # Juhani Junkala
oga "level2.mp3"         jungle.mp3     # Juhani Junkala
oga "Map.ogg"            water.ogg      # SketchyLogic
oga "Venus.ogg"          city.ogg       # SketchyLogic
oga "Mercury.ogg"        factory.ogg    # SketchyLogic
oga "Mars.ogg"           caves.ogg      # SketchyLogic
oga "Boss.ogg"           bunker.ogg     # SketchyLogic
oga "ending.mp3"         victory.mp3    # Juhani Junkala

echo "done: $(ls assets/sounds | wc -l | tr -d ' ') sounds, $(ls assets/music | wc -l | tr -d ' ') music tracks"
