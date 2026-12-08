"""規則式電腦玩家(不使用任何 AI API)。

一般回合只能出一張牌(數字或技能擇一);指定回合要出兩張(不可技能+技能)。
- 數字牌:優先選不會讓總數達到炸彈值的牌(安全牌中取最大者);沒有安全牌就出最小點數。
- 技能:接近炸彈值(≥80%)或沒有安全牌時優先倒退;沒安全牌又沒有可用護盾時重抽;
        指定可選任何其他玩家(偏好真人);雙倍只在「還要再出一張數字牌」時才有意義。
- 逢十獎勵(技能牌已滿):新技能比最弱的現有技能更有價值才換,否則放棄。
"""
from . import rules
from .state import PHASE_ACTION, PHASE_BONUS, PHASE_OVER, PHASE_SHIELD

NEAR_RATIO = 0.8
SKILL_VALUE = {"shield": 6, "rewind": 5, "assign": 4, "redraw": 3, "reverse": 2, "double": 1, "fog": 2}


def _effective(g, card):
    return card * 2 if g.double_active else card


def _safe_cards(g, p):
    return [i for i, c in enumerate(p.numbers) if g.total + _effective(g, c) < g.bomb]


def choose_card(g, p):
    if g.fogged:      # 電腦也看不到總數,只能亂出
        return g.ai_rng.randrange(len(p.numbers))
    safe = _safe_cards(g, p)
    if safe:
        return max(safe, key=lambda i: (p.numbers[i], -i))
    return min(range(len(p.numbers)), key=lambda i: (p.numbers[i], i))


def choose_skill(g, p):
    """回傳 (skill_index, target_id) 或 None(這張牌改出數字牌)。"""
    if g.skill_used_turn or not p.skills or g.fogged:
        return None
    skills = p.skills
    ratio = g.total / g.bomb
    safe = _safe_cards(g, p)
    shield_ready = "shield" in skills and not p.shield_used

    def at(name):
        return skills.index(name) if name in skills else None

    i = at("rewind")
    if i is not None and (ratio >= NEAR_RATIO or not safe):
        return i, None

    i = at("redraw")
    if i is not None and not safe and not shield_ready:
        return i, None

    # 雙倍:只有本回合還要再出數字牌(指定回合的第一張)才有效
    i = at("double")
    if (i is not None and g.plays_remaining == 2 and p.numbers
            and g.total + 2 * min(p.numbers) < g.bomb * NEAR_RATIO and g.ai_rng.random() < 0.5):
        return i, None

    i = at("assign")
    if i is not None:
        others = [q for q in g.players if q.id != p.id]
        humans = [q for q in others if not q.is_ai]
        chance = 0.6 if humans else (0.3 if ratio < 0.6 else 0.1)
        if g.ai_rng.random() < chance:
            pool = humans or others
            return i, g.ai_rng.choice(pool).id

    i = at("fog")
    if i is not None and ratio >= 0.5 and g.ai_rng.random() < 0.5:
        return i, None

    i = at("reverse")
    if i is not None and ratio < NEAR_RATIO and g.ai_rng.random() < 0.25:
        return i, None
    return None


def choose_bonus(g, p):
    """回傳要換掉的技能牌索引,或 None(放棄獎勵)。"""
    def value(s):
        return 0 if (s == "shield" and p.shield_used) else SKILL_VALUE[s]
    worst = min(range(len(p.skills)), key=lambda k: (value(p.skills[k]), k))
    return worst if value(g.pending_skill) > value(p.skills[worst]) else None


def ai_step(g):
    """替目前的電腦玩家執行一個動作。"""
    p = g.current_player
    if not p.is_ai:
        raise ValueError("目前不是電腦玩家的回合")
    if g.phase == PHASE_SHIELD:
        rules.resolve_shield(g, p.id, True)
    elif g.phase == PHASE_BONUS:
        idx = choose_bonus(g, p)
        if idx is None:
            rules.resolve_bonus_skip(g, p.id)
        else:
            rules.resolve_bonus_swap(g, p.id, "skill", idx)
    elif g.phase == PHASE_ACTION:
        choice = choose_skill(g, p)
        if choice is not None:
            rules.use_skill(g, p.id, choice[0], choice[1])
        else:
            rules.play_number(g, p.id, choose_card(g, p))


def run_ai_until_human(g, max_steps=5000):
    """連續執行電腦動作,直到輪到真人或遊戲結束(測試/模擬使用)。"""
    steps = 0
    while g.phase != PHASE_OVER and g.current_player.is_ai:
        ai_step(g)
        steps += 1
        if steps > max_steps:
            raise RuntimeError("電腦玩家步數過多,疑似無法結束")
    return steps
