"""全電腦玩家整局模擬:每一步都檢查手牌 5 張 / 技能牌 3 張上限等不變式。

用法: python -m game.simulate [局數] [種子]
"""
import random
import sys

from . import ai, rules
from .state import PHASE_OVER, Game

MAX_STEPS = 20000


def simulate_game(player_count, bomb, seed):
    g = Game(
        [{"name": f"電腦{i + 1}", "is_ai": True} for i in range(player_count)],
        bomb,
        seed=seed,
    )
    for p in g.players:
        assert len(p.numbers) == 5 and not p.skills, "開局應為 5 張數字牌、0 張技能牌"
    rules.check_invariants(g)
    steps = 0
    while g.phase != PHASE_OVER:
        ai.ai_step(g)
        rules.check_invariants(g)
        steps += 1
        if steps > MAX_STEPS:
            raise RuntimeError(f"seed={seed} 超過 {MAX_STEPS} 步仍未結束")
    assert g.loser_id is not None
    assert sorted(g.winner_ids + [g.loser_id]) == sorted(p.id for p in g.players)
    return {"steps": steps, "turns": g.turn_count, "players": player_count, "bomb": bomb}


def simulate_many(games=100, seed=0):
    rng = random.Random(seed)
    results = []
    for k in range(games):
        n = 8 if k < 20 else rng.randint(3, 8)   # 前 20 局固定 8 人,確保涵蓋 8 人局
        bomb = rng.randint(20, 100)
        results.append(simulate_game(n, bomb, seed=rng.randrange(10**9)))
    return results


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    s = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    res = simulate_many(n, s)
    print(f"完成 {len(res)} 局,全部正常結束。")
    print(f"8 人局:{sum(r['players'] == 8 for r in res)} 局;"
          f"平均回合數:{sum(r['turns'] for r in res) / len(res):.1f};"
          f"最長:{max(r['turns'] for r in res)} 回合")
