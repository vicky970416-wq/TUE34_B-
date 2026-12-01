"""整局模擬:全電腦玩家 ≥100 局(含 8 人局)皆正常結束,且持續檢查上限。"""
from helpers import make_game  # noqa: F401

from game import simulate


def test_simulate_100_games_including_8_players():
    results = simulate.simulate_many(games=100, seed=2024)
    assert len(results) == 100
    assert sum(r["players"] == 8 for r in results) >= 20
    assert {r["players"] for r in results} >= {3, 8}


def test_simulate_every_player_count_and_bomb_extremes():
    for n in range(3, 9):
        for bomb in (20, 100):
            simulate.simulate_game(n, bomb, seed=n * 1000 + bomb)
