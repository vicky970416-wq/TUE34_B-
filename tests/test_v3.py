"""V3.0:血量、假炸彈、迷霧彈、指示燈。"""
from helpers import make_game, set_hand, force_number

from game import rules
from game.state import PHASE_ACTION, PHASE_OVER


def boom(g, pid):
    g.total = g.bomb - 1
    set_hand(g.player_by_id(pid), [5, 5, 5, 5, 5])
    rules.play_number(g, pid, 0)


def test_explosion_costs_one_hp_and_resets():
    g = make_game(hp=3)
    force_number(g, 2)
    g.safe_plays = 4
    boom(g, 0)
    p = g.players[0]
    assert p.hp == 2 and g.total == 0 and g.safe_plays == 0
    assert g.phase == PHASE_ACTION and g.current_player.id == 1
    assert len(p.numbers) == 5


def test_third_explosion_ends_game():
    g = make_game(hp=3)
    g.players[0].hp = 1
    boom(g, 0)
    assert g.phase == PHASE_OVER and g.loser_id == 0 and sorted(g.winner_ids) == [1, 2]


def test_fake_bomb_keeps_hp():
    g = make_game(hp=3, fake_chance=1.0)
    boom(g, 0)
    assert g.players[0].hp == 3 and g.total == 0 and g.phase == PHASE_ACTION
    assert any(e["type"] == "fake_bomb" for e in g.events)


def test_explosion_in_assigned_turn_ends_that_turn():
    g = make_game(hp=3)
    g.plays_remaining = g.plays_total = 2
    boom(g, 0)
    assert g.current_player.id == 1 and g.plays_remaining == 1


def test_safe_number_cards_light_lamps():
    g = make_game(hp=3)
    set_hand(g.players[0], [3, 3, 3, 3, 3])
    rules.play_number(g, 0, 0)
    assert g.safe_plays == 1


def test_fog_hides_total_for_three_turns():
    g = make_game(hp=3, bomb=100)
    g.total = 33
    set_hand(g.players[0], [1], ["fog"])
    rules.use_skill(g, 0, 0)
    for _ in range(3):
        d = g.to_dict(0)
        assert d["fogged"] and d["total"] is None and d["ratio"] is None and d["remaining"] is None
        p = g.current_player
        set_hand(p, [1, 1, 1, 1, 1])
        g.events = []
        rules.play_number(g, p.id, 0)
        assert all(e["data"].get("total") is None for e in g.events)
    assert g.to_dict(0)["total"] == 36


def test_explosion_clears_fog():
    g = make_game(hp=3)
    g.fog_until = g.turn_count + 3
    boom(g, 0)
    assert not g.fogged
