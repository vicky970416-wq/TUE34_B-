"""抽牌機制:10,000 次分布、種子可重現、牌庫不會耗盡。"""
from collections import Counter

from helpers import make_game  # noqa: F401  (同時設定 sys.path)

from game.deck import Deck, SKILL_WEIGHTS
from game.state import Game


def test_number_distribution_uniform_over_10000_draws():
    d = Deck(seed=12345)
    c = Counter(d.draw_number() for _ in range(10000))
    assert set(c) == set(range(1, 11))
    for v in range(1, 11):
        assert 850 <= c[v] <= 1150, f"數字 {v} 出現 {c[v]} 次,偏離 10% 過多"


def test_skill_distribution_matches_3_3_3_2_2_2():
    d = Deck(seed=999)
    c = Counter(d.draw_skill() for _ in range(10000))
    total_w = sum(SKILL_WEIGHTS.values())
    assert set(c) == set(SKILL_WEIGHTS)
    for skill, w in SKILL_WEIGHTS.items():
        expected = 10000 * w / total_w
        assert abs(c[skill] - expected) <= 250, f"{skill}: {c[skill]} vs 期望 {expected:.0f}"
    # 3:3:3 與 2:2:2 的相對關係
    assert min(c["shield"], c["rewind"], c["redraw"]) > max(c["double"], c["reverse"], c["assign"])


def test_seed_is_reproducible():
    a, b, other = Deck(seed=42), Deck(seed=42), Deck(seed=43)
    sa = [(a.draw_number(), a.draw_skill()) for _ in range(200)]
    sb = [(b.draw_number(), b.draw_skill()) for _ in range(200)]
    so = [(other.draw_number(), other.draw_skill()) for _ in range(200)]
    assert sa == sb
    assert sa != so


def test_game_with_same_seed_deals_same_hands():
    names = [{"name": f"P{i}"} for i in range(4)]
    g1, g2 = Game(names, 50, seed=5), Game(names, 50, seed=5)
    assert [(p.name, p.numbers) for p in g1.players] == [(p.name, p.numbers) for p in g2.players]


def test_deck_is_infinite_never_exhausts():
    d = Deck(seed=1)
    for _ in range(50000):       # 遠超過原本 40 張數字牌 / 14 張技能牌
        assert 1 <= d.draw_number() <= 10
        assert d.draw_skill() in SKILL_WEIGHTS


def test_draw_any_follows_full_deck_ratio_40_to_17():
    d = Deck(seed=2026)
    kinds = Counter(d.draw_any()[0] for _ in range(20000))
    frac = kinds["number"] / 20000
    assert abs(frac - 40 / 57) < 0.02, f"數字牌比例 {frac:.3f},應約 {40 / 57:.3f}"
    skills = Counter(v for k, v in (d.draw_any() for _ in range(30000)) if k == "skill")
    assert set(skills) == set(SKILL_WEIGHTS)
    for name, w in SKILL_WEIGHTS.items():
        expected = sum(skills.values()) * w / sum(SKILL_WEIGHTS.values())
        assert abs(skills[name] - expected) < 0.15 * expected + 60, (name, skills[name], expected)


def test_exclude_shield_never_returns_shield_but_keeps_other_skills():
    d = Deck(seed=5)
    got = Counter(d.draw_skill(exclude_shield=True) for _ in range(6000))
    assert "shield" not in got and len(got) == len(SKILL_WEIGHTS) - 1
    got_any = Counter(v for k, v in (d.draw_any(exclude_shield=True) for _ in range(6000)) if k == "skill")
    assert "shield" not in got_any
