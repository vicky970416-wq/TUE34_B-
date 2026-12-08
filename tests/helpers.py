"""測試輔助:建立可控制手牌與抽牌結果的遊戲。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.state import Game  # noqa: E402


def make_game(n=3, bomb=50, seed=1, ai_flags=None, hp=1, fake_chance=0.0):
    """順序固定(不洗牌):玩家 0 先手,順時針。
    預設 1 血、沒有假炸彈,讓舊規則測試維持「爆一次就結束」。"""
    flags = ai_flags or [False] * n
    g = Game([{"name": f"P{i}", "is_ai": flags[i]} for i in range(n)], bomb,
             seed=seed, shuffle_order=False, hp=hp, fake_chance=fake_chance)
    g.pop_events()
    return g


def set_hand(p, numbers, skills=()):
    p.numbers = list(numbers)
    p.skills = list(skills)


def force_number(g, value):
    """之後所有補牌都抽到 value。"""
    g.deck.draw_number = lambda: value


def force_skill(g, skill):
    """之後所有技能牌(逢十獎勵)都抽到 skill;同時記錄呼叫時的 exclude_shield 參數。"""
    calls = []

    def fake(exclude_shield=False):
        calls.append(exclude_shield)
        return skill

    g.deck.draw_skill = fake
    return calls


def force_any(g, kind, value):
    """重抽技能抽到的新牌:("number", 7) 或 ("skill", "reverse");回傳 exclude_shield 記錄。"""
    calls = []

    def fake(exclude_shield=False):
        calls.append(exclude_shield)
        return kind, value

    g.deck.draw_any = fake
    return calls


def assign_to(g, *player_ids):
    """讓目前回合結束後輪到被指定的玩家(直接標記指定並換到下一位)。"""
    g.assigned_ids = set(player_ids)


def sequence_numbers(g, values):
    it = iter(values)
    g.deck.draw_number = lambda: next(it)
