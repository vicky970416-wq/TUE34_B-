"""無限牌庫:每次抽牌彼此獨立,可傳入種子重現結果。"""
import random

NUMBER_VALUES = tuple(range(1, 11))

# 權重 3:3:3:2:2:2:2(護盾/倒退/重抽 較常見)
SKILL_WEIGHTS = {
    "shield": 3,
    "rewind": 3,
    "redraw": 3,
    "double": 2,
    "reverse": 2,
    "assign": 2,
    "fog": 2,
}
SKILL_NAMES = tuple(SKILL_WEIGHTS)
SKILL_ZH = {
    "shield": "護盾",
    "rewind": "倒退",
    "redraw": "重抽",
    "double": "雙倍",
    "reverse": "反轉",
    "assign": "指定",
    "fog": "迷霧彈",
}


# 重抽用的「完整牌庫」比例:數字牌 40 張 : 技能牌 17 張
FULL_DECK_NUMBER_CARDS = 40
FULL_DECK_SKILL_CARDS = sum(SKILL_WEIGHTS.values())   # 17


class Deck:
    """無限供應的數字牌/技能牌來源。永遠不會耗盡,沒有洗牌或回收。"""

    def __init__(self, seed=None):
        self.rng = random.Random(seed)

    def draw_number(self):
        return self.rng.choice(NUMBER_VALUES)

    def draw_skill(self, exclude_shield=False):
        """抽技能牌。exclude_shield=True(該玩家已用過護盾)時不會抽到護盾,
        等同「抽到護盾就重抽其他技能牌」。"""
        names = [n for n in SKILL_NAMES if not (exclude_shield and n == "shield")]
        return self.rng.choices(names, weights=[SKILL_WEIGHTS[n] for n in names])[0]

    def draw_any(self, exclude_shield=False):
        """從完整牌庫抽一張(重抽技能用):回傳 ("number", 點數) 或 ("skill", 技能)。"""
        if self.rng.randrange(FULL_DECK_NUMBER_CARDS + FULL_DECK_SKILL_CARDS) < FULL_DECK_NUMBER_CARDS:
            return "number", self.draw_number()
        return "skill", self.draw_skill(exclude_shield)
