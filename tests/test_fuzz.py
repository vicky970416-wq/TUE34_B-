"""隨機合法動作模糊測試:涵蓋電腦玩家不會走到的路徑(隨機護盾選擇、隨機換/放棄獎勵、
隨機指定對象、技能與數字牌隨機擇一)。每一步都檢查手牌 ≤5、技能牌 ≤3 等不變式,並確認遊戲會結束。
"""
import random

from helpers import make_game  # noqa: F401  (設定 sys.path)

from game import rules
from game.state import PHASE_ACTION, PHASE_BONUS, PHASE_OVER, PHASE_SHIELD, Game

MAX_STEPS = 5000


def random_step(g, rng, stats):
    p = g.current_player
    if g.phase == PHASE_SHIELD:
        use = rng.random() < 0.7
        rules.resolve_shield(g, p.id, use)
        stats["shield_" + ("yes" if use else "no")] += 1
    elif g.phase == PHASE_BONUS:
        if rng.random() < 0.5:
            rules.resolve_bonus_skip(g, p.id)
            stats["bonus_skip"] += 1
        else:
            rules.resolve_bonus_swap(g, p.id, "skill", rng.randrange(len(p.skills)))
            stats["bonus_swap"] += 1
    else:
        usable = [i for i, s in enumerate(p.skills) if s != "shield"]
        if usable and not g.skill_used_turn and rng.random() < 0.5:
            i = rng.choice(usable)
            target = None
            if p.skills[i] == "assign":
                target = rng.choice([q.id for q in g.players if q.id != p.id])
            stats["skill_" + p.skills[i]] += 1
            if g.plays_total == 2:
                stats["skill_in_assigned_turn"] += 1
            rules.use_skill(g, p.id, i, target)
        else:
            if g.plays_total == 2:
                stats["number_in_assigned_turn"] += 1
            rules.play_number(g, p.id, rng.randrange(len(p.numbers)))


def run_random_game(seed):
    rng = random.Random(seed)
    n = rng.randint(3, 8)
    g = Game([{"name": f"P{i}"} for i in range(n)], rng.randint(40, 100), seed=seed)
    # 隨機給合法的初始手牌(合計 5 張、技能 0～3 張),才能走到「技能牌已滿」等少見路徑
    for q in g.players:
        k = rng.randint(0, 3)
        q.skills = [rng.choice(["rewind", "redraw", "double", "reverse", "assign", "shield"]) for _ in range(k)]
        q.numbers = [rng.randint(1, 10) for _ in range(5 - k)]
        q.shield_used = rng.random() < 0.3
    rules.check_invariants(g)
    stats = {k: 0 for k in (
        "shield_yes", "shield_no", "bonus_skip", "bonus_swap", "skill_in_assigned_turn",
        "number_in_assigned_turn", "skill_rewind", "skill_redraw", "skill_double",
        "skill_reverse", "skill_assign", "skill_fog")}
    steps = 0
    while g.phase != PHASE_OVER:
        random_step(g, rng, stats)
        rules.check_invariants(g)
        steps += 1
        assert steps < MAX_STEPS, f"seed={seed} 超過 {MAX_STEPS} 步仍未結束"
    assert g.loser_id is not None and len(g.winner_ids) == n - 1
    return stats


def test_random_legal_play_never_breaks_hand_or_skill_limits():
    total = {}
    for seed in range(400):
        for k, v in run_random_game(seed).items():
            total[k] = total.get(k, 0) + v
    # 確認這批隨機對局真的走過各條特殊路徑(否則測試沒意義)
    for k in ("shield_yes", "shield_no", "bonus_skip", "bonus_swap", "skill_in_assigned_turn",
              "number_in_assigned_turn", "skill_rewind", "skill_redraw", "skill_double",
              "skill_reverse", "skill_assign", "skill_fog"):
        assert total[k] > 0, f"隨機測試從未走到:{k}"
