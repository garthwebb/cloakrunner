"""Headless smoke test: exercises every level, enemy type and player ability
without opening a window. Run: .venv/bin/python tests/smoke_test.py"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import settings as S            # noqa: E402
from game.game import Game, PLAYING, GAME_OVER, LEVEL_DONE, VICTORY  # noqa: E402

DT = 1 / 60


def step(game, frames, inp):
    for i in range(frames):
        if game.state != PLAYING:
            break
        if i % 45 == 0:
            game.player.jump()
        if i % 45 == 5:
            game.player.jump()          # double jump + flip
        if i % 90 == 20:
            game.player.try_slide()
        if i % 90 == 25:
            game.do_kick()              # sweep while sliding
        if i % 60 == 40:
            game.do_kick()
        game.update_playing(DT, inp)
        game.draw()


def main():
    game = Game()
    run_inp = S.Input(right=True, shoot=True)
    aim_inp = S.Input(up=True, shoot=True)

    for i in range(len(S.LEVELS)):
        game.start_level(i)
        game.state = PLAYING
        step(game, 240, run_inp)
        step(game, 60, aim_inp)
        game.player.limit = S.LIMIT_MAX
        game.do_limit_break()
        step(game, 60, run_inp)
        assert game.state in (PLAYING, GAME_OVER, LEVEL_DONE), game.state
        print(f"level {i + 1} ({S.LEVELS[i]['name']}): ok, "
              f"{len(game.enemies)} robots alive, kills={game.kills}")

    # boss fight: engage, survive a few volleys, then finish it
    game.start_level(6)
    game.state = PLAYING
    game.player.x = game.level.width - 1100
    step(game, 300, S.Input(shoot=True))
    assert game.boss.engaged, "boss never engaged"
    assert not game.level.exit_open, "exit open before boss died"
    game.player.hurt_timer = 1e9        # keep the test alive through the barrage
    game.state = PLAYING
    while game.boss.hp > 0:
        game.damage_enemy(game.boss, 10)
    assert game.level.exit_open, "exit did not open after boss death"
    game.update_playing(DT, S.Input())
    game.draw()

    # touching the exit on the last level wins the game
    game.player.x = game.level.exit_rect.centerx
    game.player.y = game.level.ground_y
    game.update_playing(DT, S.Input())
    assert game.state == VICTORY, game.state
    print("boss fight + victory: ok")
    print("SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
