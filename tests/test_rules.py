"""規則測試(依 V1.0 規則修正版):六種技能、逢十獎勵、護盾、指定回合、爆炸判定。

只使用純 assert,可由 pytest 或 tests/run_tests.py 執行。
手牌設定一律符合「合計 ≤5、技能牌 ≤3」。
"""
from helpers import assign_to, force_any, force_number, force_skill, make_game, set_hand

from game import rules
from game.state import (
    PHASE_ACTION,
    PHASE_BONUS,
    PHASE_OVER,
    PHASE_SHIELD,
    Game,
    RuleError,
)


def expect_error(code, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except RuleError as e:
        assert e.code == code, f"預期錯誤碼 {code},實際 {e.code}"
        assert e.message, "錯誤必須有提示文字"
        return e
    raise AssertionError(f"預期 RuleError({code}) 但沒有發生")


def begin_assigned(g, pid):
    """讓 pid 進入「被指定」的回合(需連出兩張牌)。"""
    assign_to(g, pid)
    g.current = (pid - 1) % len(g.players)
    rules.end_turn(g)
    assert g.current_player.id == pid and g.plays_remaining == 2 and g.plays_total == 2
    g.pop_events()


def types(g):
    return [e["type"] for e in g.events]


# ================================================================ 開局
def test_deal_3_players():
    g = Game([{"name": f"A{i}"} for i in range(3)], 50, seed=7)
    for p in g.players:
        assert len(p.numbers) == 5 and p.skills == [] and not p.shield_used
    assert g.total == 0 and g.phase == PHASE_ACTION


def test_deal_8_players():
    g = Game([{"name": f"A{i}"} for i in range(8)], 100, seed=7)
    assert len(g.players) == 8
    for p in g.players:
        assert len(p.numbers) == 5 and p.skills == []


def test_setup_validation():
    expect_error("bad_players", Game, [{"name": "a"}, {"name": "b"}], 50)
    expect_error("bad_players", Game, [{"name": str(i)} for i in range(9)], 50)
    three = [{"name": str(i)} for i in range(3)]
    expect_error("bad_bomb", Game, three, 19)
    expect_error("bad_bomb", Game, three, 101)
    Game(three, 20)
    Game(three, 100)


def test_start_order_is_random_but_seeded():
    names = [{"name": f"P{i}"} for i in range(8)]
    orders = {tuple(p.name for p in Game(names, 50, seed=s).players) for s in range(20)}
    assert len(orders) > 1                                   # 開局隨機決定順序
    assert [p.name for p in Game(names, 50, seed=3).players] == [p.name for p in Game(names, 50, seed=3).players]


# ================================================================ 數字牌 / 補牌 / 一般回合
def test_play_number_adds_total_refills_and_ends_turn():
    g = make_game()
    set_hand(g.players[0], [3, 4, 5, 6, 7])
    force_number(g, 9)
    rules.play_number(g, 0, 0)
    assert g.total == 3
    assert g.players[0].numbers == [4, 5, 6, 7, 9]
    assert g.current_player.id == 1


def test_normal_turn_is_exactly_one_card_number_or_skill():
    g = make_game()
    set_hand(g.players[0], [1, 1, 1, 1], ["double"])
    rules.use_skill(g, 0, 0)                                  # 用技能 = 這回合的那一張牌
    assert g.current_player.id == 1                           # 回合立即結束
    expect_error("not_your_turn", rules.play_number, g, 0, 0)  # 不能再補打數字牌


def test_refill_only_up_to_five_cards_total():
    g = make_game()
    set_hand(g.players[0], [3, 4, 5], ["double", "reverse"])  # 合計 5
    force_number(g, 9)
    rules.play_number(g, 0, 0)                                # 打出後 4 張 → 補到 5
    assert g.players[0].hand_size == 5 and g.players[0].numbers == [4, 5, 9]


def test_using_skill_does_not_refill():
    g = make_game()
    set_hand(g.players[0], [1, 2, 3], ["double", "reverse"])
    rules.use_skill(g, 0, 0)
    assert g.players[0].hand_size == 4                        # 使用技能後不補牌
    assert g.players[0].numbers == [1, 2, 3]


def test_refill_after_bonus_and_no_refill_when_bonus_fills_hand():
    g = make_game()
    g.total = 5
    set_hand(g.players[0], [5, 1, 1], ["double", "reverse"])   # 合計 5
    force_skill(g, "assign")
    force_number(g, 9)
    rules.play_number(g, 0, 0)                                 # 10 → 獎勵讓手牌回到 5 張
    assert sorted(g.players[0].skills) == ["assign", "double", "reverse"]
    assert g.players[0].numbers == [1, 1]                      # 不再額外補牌
    assert g.players[0].hand_size == 5
    assert "refill" not in types(g)


def test_bonus_is_processed_before_refill():
    g = make_game()
    g.total = 5
    set_hand(g.players[0], [5, 1, 1], [])
    force_skill(g, "double")
    force_number(g, 4)
    rules.play_number(g, 0, 0)
    t = types(g)
    assert t.index("bonus_granted") < t.index("refill")        # 先獎勵,最後才補牌
    assert g.players[0].hand_size == 4                         # 2 數字 + 1 技能 + 補 1 張


# ================================================================ 倒退
def test_rewind_reduces_by_five_ends_turn_no_refill():
    g = make_game(bomb=80)
    g.total = 12
    set_hand(g.players[0], [3, 3, 3, 3], ["rewind"])
    rules.use_skill(g, 0, 0)
    assert g.total == 7
    assert g.players[0].skills == [] and len(g.players[0].numbers) == 4
    assert g.current_player.id == 1


def test_rewind_floor_zero_and_no_bonus_for_zero():
    g = make_game()
    g.total = 3
    set_hand(g.players[0], [1, 1, 1, 1], ["rewind"])
    force_skill(g, "double")
    rules.use_skill(g, 0, 0)
    assert g.total == 0
    assert g.players[0].skills == []                          # 總數 0 不算 10 的倍數


def test_rewind_to_multiple_of_ten_gives_bonus_directly():
    g = make_game(bomb=80)
    g.total = 15
    set_hand(g.players[0], [1, 2, 3, 4], ["rewind"])
    force_skill(g, "double")
    rules.use_skill(g, 0, 0)
    assert g.total == 10
    assert g.players[0].skills == ["double"] and g.players[0].hand_size == 5
    assert g.current_player.id == 1


def test_rewind_to_multiple_of_ten_with_full_skills_offers_choice():
    g = make_game(bomb=80)
    g.total = 25
    set_hand(g.players[0], [1, 2], ["rewind", "double", "reverse"])  # 用掉倒退後技能 2 張
    force_skill(g, "assign")
    rules.use_skill(g, 0, 0)
    assert g.total == 20 and g.phase == PHASE_ACTION           # 技能牌 <3 → 直接取得
    assert sorted(g.players[0].skills) == ["assign", "double", "reverse"]


def test_rewind_rechecks_explosion_without_shield():
    g = make_game(bomb=50)
    g.total = 55
    set_hand(g.players[0], [1, 1, 1, 1], ["rewind"])
    rules.use_skill(g, 0, 0)                                  # 55 → 50,仍 ≥ 50
    assert g.total == 50 and g.phase == PHASE_OVER and g.loser_id == 0


def test_rewind_rechecks_explosion_with_shield_then_bonus():
    g = make_game(bomb=50)
    g.total = 55
    set_hand(g.players[0], [1, 1, 1], ["rewind", "shield"])
    force_skill(g, "double")
    rules.use_skill(g, 0, 0)                                  # 50 ≥ 50 → 護盾詢問
    assert g.phase == PHASE_SHIELD
    rules.resolve_shield(g, 0, True)
    assert g.total == 50                                      # 總數不變
    assert g.players[0].skills == ["double"]                  # 50 是 10 的倍數 → 仍給逢十獎勵
    assert g.phase == PHASE_ACTION and g.current_player.id == 1


def test_rewind_below_bomb_does_not_explode():
    g = make_game(bomb=50)
    g.total = 53
    set_hand(g.players[0], [1, 1, 1, 1], ["rewind"])
    rules.use_skill(g, 0, 0)
    assert g.total == 48 and g.phase == PHASE_ACTION and g.current_player.id == 1


# ================================================================ 重抽
def test_redraw_new_skill_replaces_redraw_card_in_place():
    g = make_game()
    set_hand(g.players[0], [1, 2, 3], ["redraw", "double"])
    force_any(g, "skill", "reverse")
    rules.use_skill(g, 0, 0)
    assert g.players[0].skills == ["reverse", "double"]       # 新牌取代重抽牌的位置
    assert g.players[0].numbers == [1, 2, 3] and g.players[0].hand_size == 5
    assert g.total == 0 and g.current_player.id == 1          # 不必打出;一般回合結束


def test_redraw_new_number_stays_in_hand():
    g = make_game()
    set_hand(g.players[0], [1, 2, 3], ["redraw", "double"])
    force_any(g, "number", 7)
    rules.use_skill(g, 0, 0)
    assert g.players[0].numbers == [1, 2, 3, 7]
    assert g.players[0].skills == ["double"] and g.players[0].hand_size == 5
    assert g.total == 0


def test_redraw_never_draws_shield_after_shield_used():
    g = make_game()
    g.players[0].shield_used = True
    set_hand(g.players[0], [1, 2, 3, 4], ["redraw"])
    calls = force_any(g, "number", 5)
    rules.use_skill(g, 0, 0)
    assert calls == [True]


# ================================================================ 雙倍
def test_double_then_number_in_assigned_turn_doubles_first_number_only():
    g = make_game(bomb=100)
    begin_assigned(g, 1)
    set_hand(g.players[1], [3, 4], ["double", "reverse", "assign"])
    force_number(g, 1)
    rules.use_skill(g, 1, 0)                                  # 先雙倍
    rules.play_number(g, 1, 0)                                # 3×2
    assert g.total == 6 and g.current_player.id == 2


def test_number_then_double_is_wasted_and_not_kept():
    g = make_game(bomb=100)
    begin_assigned(g, 1)
    set_hand(g.players[1], [3, 4, 1], ["double", "reverse"])
    force_number(g, 1)
    rules.play_number(g, 1, 0)                                # 先打 3 → total 3
    rules.use_skill(g, 1, 0)                                  # 再雙倍:這回合已沒有下一張
    assert g.total == 3 and g.current_player.id == 2
    assert g.double_active is False                           # 不保留到下一回合
    set_hand(g.players[2], [4, 1, 1, 1, 1])
    rules.play_number(g, 2, 0)
    assert g.total == 7                                       # 4 不受影響


def test_double_in_normal_turn_has_no_effect_on_next_turn():
    g = make_game(bomb=100)
    set_hand(g.players[0], [1, 1, 1, 1], ["double"])
    rules.use_skill(g, 0, 0)
    assert g.double_active is False and g.current_player.id == 1


# ================================================================ 反轉
def test_reverse_in_normal_turn_changes_direction_for_next_player():
    g = make_game(n=4)
    set_hand(g.players[0], [1, 1, 1, 1], ["reverse"])
    rules.use_skill(g, 0, 0)
    assert g.direction == -1 and g.current_player.id == 3
    force_number(g, 1)
    rules.play_number(g, 3, 0)
    assert g.current_player.id == 2


def test_reverse_in_assigned_turn_takes_effect_from_next_player():
    g = make_game(n=4, bomb=100)
    begin_assigned(g, 1)
    set_hand(g.players[1], [1, 1, 1, 1], ["reverse"])
    force_number(g, 1)
    rules.use_skill(g, 1, 0)
    assert g.direction == -1                                  # 方向已記錄
    rules.play_number(g, 1, 0)
    assert g.current_player.id == 2                           # 仍以回合開始時的方向決定下一位
    rules.play_number(g, 2, 0)
    assert g.current_player.id == 1                           # 從下一位玩家起改為反方向


# ================================================================ 指定
def test_assign_can_target_any_other_player_not_only_next():
    g = make_game(n=4, bomb=100)
    set_hand(g.players[0], [1, 1, 1, 1], ["assign"])
    force_number(g, 1)
    rules.use_skill(g, 0, 0, target_id=3)                     # 不是下一位
    assert g.assigned_ids == {3} and g.current_player.id == 1 and g.plays_remaining == 1
    rules.play_number(g, 1, 0)
    rules.play_number(g, 2, 0)
    assert g.current_player.id == 3 and g.plays_remaining == 2
    rules.play_number(g, 3, 0)
    assert g.current_player.id == 3                           # 還沒完成第二張
    rules.play_number(g, 3, 0)
    assert g.current_player.id == 0                           # 依原方向輪到下一位,不跳人
    assert g.assigned_ids == set()


def test_assign_target_validation_keeps_skill():
    g = make_game(n=4)
    set_hand(g.players[0], [1, 1, 1, 1], ["assign"])
    expect_error("need_target", rules.use_skill, g, 0, 0)
    expect_error("cannot_assign_self", rules.use_skill, g, 0, 0, target_id=0)
    expect_error("no_player", rules.use_skill, g, 0, 0, target_id=99)
    assert g.players[0].skills == ["assign"] and g.current_player.id == 0


def test_repeated_assign_does_not_stack():
    g = make_game(bomb=100)
    set_hand(g.players[0], [1, 1, 1, 1], ["assign"])
    set_hand(g.players[1], [1, 1, 1, 1], ["assign"])
    force_number(g, 1)
    rules.use_skill(g, 0, 0, target_id=2)
    assert g.assigned_ids == {2} and g.current_player.id == 1
    rules.use_skill(g, 1, 0, target_id=2)                      # 同一位被第二次指定
    assert g.current_player.id == 2 and g.plays_total == 2 and g.plays_remaining == 2
    rules.play_number(g, 2, 0)
    rules.play_number(g, 2, 0)
    assert g.current_player.id == 0                           # 只打兩張,不累積


def test_assigned_player_can_assign_someone_else():
    g = make_game(n=4, bomb=100)
    begin_assigned(g, 1)
    set_hand(g.players[1], [1, 1, 1], ["assign", "double"])
    force_number(g, 1)
    rules.use_skill(g, 1, 0, target_id=3)
    assert g.assigned_ids == {3} and g.current_player.id == 1 and g.plays_remaining == 1
    rules.play_number(g, 1, 0)
    assert g.current_player.id == 2


# ================================================================ 指定回合:三種組合
def test_assigned_turn_number_then_number():
    g = make_game(bomb=100)
    begin_assigned(g, 1)
    set_hand(g.players[1], [2, 3, 1, 1, 1])
    force_number(g, 1)
    rules.play_number(g, 1, 0)
    assert g.current_player.id == 1 and g.plays_remaining == 1 and g.phase == PHASE_ACTION
    rules.play_number(g, 1, 0)
    assert g.total == 5 and g.current_player.id == 2


def test_assigned_turn_number_then_skill():
    g = make_game(bomb=100)
    g.total = 20
    begin_assigned(g, 1)
    set_hand(g.players[1], [2, 1, 1], ["rewind"])
    force_number(g, 1)
    rules.play_number(g, 1, 0)                                # 22
    assert g.current_player.id == 1
    assert g.players[1].hand_size == 4                        # 2 數字 + 1 技能 + 補 1 張
    rules.use_skill(g, 1, 0)                                  # 倒退 → 17
    assert g.total == 17 and g.current_player.id == 2


def test_assigned_turn_skill_then_number():
    g = make_game(bomb=100)
    g.total = 20
    begin_assigned(g, 1)
    set_hand(g.players[1], [2, 1, 1], ["rewind"])
    force_number(g, 1)
    rules.use_skill(g, 1, 0)                                  # 先倒退 → 15
    assert g.total == 15 and g.current_player.id == 1 and g.plays_remaining == 1
    rules.play_number(g, 1, 0)                                # 再打 2 → 17
    assert g.total == 17 and g.current_player.id == 2


def test_assigned_turn_skill_then_skill_not_allowed():
    g = make_game(bomb=100)
    begin_assigned(g, 1)
    set_hand(g.players[1], [1, 1], ["double", "reverse", "rewind"])
    rules.use_skill(g, 1, 0)
    expect_error("skill_not_allowed", rules.use_skill, g, 1, 0)
    assert g.players[1].skills == ["reverse", "rewind"] and g.current_player.id == 1


def test_each_card_in_assigned_turn_gets_its_own_bonus_check():
    g = make_game(bomb=100)
    g.total = 8
    begin_assigned(g, 1)
    set_hand(g.players[1], [2, 10, 1], [])
    force_skill(g, "double")
    force_number(g, 1)
    rules.play_number(g, 1, 0)                                # 8+2=10 → 先處理獎勵
    assert g.total == 10 and g.players[1].skills == ["double"]
    assert g.current_player.id == 1 and g.plays_remaining == 1
    rules.play_number(g, 1, 0)                                # 第二張:20 → 再次獎勵
    assert g.total == 20 and g.players[1].skills == ["double", "double"]
    assert g.current_player.id == 2


def test_assigned_turn_shield_success_still_requires_second_card():
    g = make_game(bomb=20)
    g.total = 15
    begin_assigned(g, 1)
    set_hand(g.players[1], [10, 1, 1], ["shield"])
    force_number(g, 1)
    rules.play_number(g, 1, 0)                                # 25 ≥ 20
    assert g.phase == PHASE_SHIELD
    rules.resolve_shield(g, 1, True)
    assert g.total == 25 and g.phase == PHASE_ACTION
    assert g.current_player.id == 1 and g.plays_remaining == 1  # 仍須打第二張
    assert "shield" not in g.players[1].skills and g.players[1].shield_used
    rules.play_number(g, 1, 0)                                # 護盾已用過 → 爆炸
    assert g.phase == PHASE_OVER and g.loser_id == 1 and sorted(g.winner_ids) == [0, 2]


def test_assigned_turn_first_card_explosion_without_shield_ends_game():
    g = make_game(bomb=20)
    g.total = 18
    begin_assigned(g, 1)
    set_hand(g.players[1], [5, 1, 1, 1, 1])
    rules.play_number(g, 1, 0)
    assert g.phase == PHASE_OVER and g.loser_id == 1


# ================================================================ 護盾
def test_shield_can_be_used_only_once_per_player_per_game():
    g = make_game(bomb=20)
    g.total = 15
    set_hand(g.players[0], [5, 1, 1], ["shield", "shield"])
    force_number(g, 1)
    rules.play_number(g, 0, 0)                                # 20 ≥ 20
    rules.resolve_shield(g, 0, True)
    assert g.players[0].shield_used and g.players[0].skills.count("shield") == 1
    g.total = 25
    g.current = 0
    g.phase = PHASE_ACTION
    rules.play_number(g, 0, 0)                                # 還有一張護盾,但已用過 → 不能用
    assert g.phase == PHASE_OVER and g.loser_id == 0


def test_shield_blocks_total_unchanged_and_next_card_explodes_again():
    g = make_game(bomb=30)
    g.total = 28
    set_hand(g.players[0], [5, 1, 1], ["shield"])
    force_number(g, 1)
    rules.play_number(g, 0, 0)
    assert g.phase == PHASE_SHIELD
    rules.resolve_shield(g, 0, True)
    assert g.total == 33 and g.current_player.id == 1         # 總數維持,不扣回
    rules.play_number(g, 1, 0)
    assert g.phase == PHASE_OVER and g.loser_id == 1


def test_shield_success_still_gives_bonus_when_total_is_multiple_of_ten():
    g = make_game(bomb=20)
    g.total = 15
    set_hand(g.players[0], [5, 1, 1], ["shield"])
    force_skill(g, "double")
    force_number(g, 1)
    rules.play_number(g, 0, 0)                                # 20 ≥ 20 且是 10 的倍數
    rules.resolve_shield(g, 0, True)
    assert g.total == 20
    assert g.players[0].skills == ["double"]                  # 仍觸發逢十獎勵


def test_shield_success_no_bonus_when_not_multiple_of_ten():
    g = make_game(bomb=30)
    g.total = 28
    set_hand(g.players[0], [5, 1, 1], ["shield"])
    force_skill(g, "double")
    rules.play_number(g, 0, 0)                                # 33
    rules.resolve_shield(g, 0, True)
    assert g.players[0].skills == []


def test_declining_shield_explodes():
    g = make_game(bomb=20)
    g.total = 19
    set_hand(g.players[0], [3, 1, 1], ["shield"])
    rules.play_number(g, 0, 0)
    rules.resolve_shield(g, 0, False)
    assert g.phase == PHASE_OVER and g.loser_id == 0


def test_shield_cannot_be_used_actively_and_is_not_consumed():
    g = make_game()
    set_hand(g.players[0], [1, 1, 1, 1], ["shield"])
    expect_error("shield_reactive", rules.use_skill, g, 0, 0)
    assert g.players[0].skills == ["shield"] and g.current_player.id == 0


def test_shield_is_reactive_and_does_not_use_skill_quota():
    g = make_game(bomb=20)
    begin_assigned(g, 1)
    set_hand(g.players[1], [10, 1, 1], ["double", "shield"])
    force_skill(g, "reverse")
    force_number(g, 1)
    rules.use_skill(g, 1, 0)                                  # 本回合的技能額度用掉了
    rules.play_number(g, 1, 0)                                # 10×2 = 20 ≥ 20
    assert g.phase == PHASE_SHIELD
    rules.resolve_shield(g, 1, True)                          # 護盾不占額度,仍可使用
    assert g.total == 20 and g.players[1].shield_used
    assert g.current_player.id == 2


def test_shield_not_asked_cannot_be_answered():
    g = make_game()
    expect_error("wrong_phase", rules.resolve_shield, g, 0, True)


def test_explosion_at_exact_bomb_value_without_shield():
    g = make_game(bomb=50)
    g.total = 45
    set_hand(g.players[0], [5, 1, 1, 1, 1])
    rules.play_number(g, 0, 0)
    assert g.phase == PHASE_OVER and g.loser_id == 0 and sorted(g.winner_ids) == [1, 2]
    expect_error("game_over", rules.play_number, g, 1, 0)


# ================================================================ 逢十獎勵
def test_bonus_with_fewer_than_three_skills_is_added_directly():
    g = make_game()
    g.total = 5
    set_hand(g.players[0], [5, 1, 1], [])
    force_skill(g, "double")
    rules.play_number(g, 0, 0)
    assert g.players[0].skills == ["double"] and g.current_player.id == 1


def test_bonus_with_three_skills_lets_player_swap_a_skill():
    g = make_game()
    g.total = 5
    set_hand(g.players[0], [5, 1], ["double", "reverse", "assign"])
    force_skill(g, "shield")
    force_number(g, 7)
    rules.play_number(g, 0, 0)
    assert g.total == 10 and g.phase == PHASE_BONUS
    assert g.pending_skill == "shield"
    assert g.to_dict(0)["pending_skill"] == "shield"          # 先讓玩家看到抽到什麼
    assert g.to_dict(1)["pending_skill"] is None
    expect_error("need_bonus_choice", rules.play_number, g, 0, 0)
    expect_error("need_bonus_choice", rules.use_skill, g, 0, 0)
    expect_error("not_your_turn", rules.resolve_bonus_skip, g, 1)
    expect_error("cannot_discard_number", rules.resolve_bonus_swap, g, 0, "number", 0)
    expect_error("no_card_selected", rules.resolve_bonus_swap, g, 0, "skill", None)
    expect_error("invalid_skill", rules.resolve_bonus_swap, g, 0, "skill", 9)
    assert g.phase == PHASE_BONUS and g.players[0].numbers == [1]   # 數字牌絕不會被丟
    rules.resolve_bonus_swap(g, 0, "skill", 1)
    assert g.players[0].skills == ["double", "shield", "assign"]
    assert g.pending_skill is None and g.phase == PHASE_ACTION
    assert g.players[0].numbers == [1, 7] and g.players[0].hand_size == 5   # 之後才補牌
    assert g.current_player.id == 1


def test_bonus_with_three_skills_player_may_decline():
    g = make_game()
    g.total = 5
    set_hand(g.players[0], [5, 1], ["double", "reverse", "assign"])
    force_skill(g, "shield")
    force_number(g, 7)
    rules.play_number(g, 0, 0)
    rules.resolve_bonus_skip(g, 0)
    assert g.players[0].skills == ["double", "reverse", "assign"]   # 新技能牌不加入手牌
    assert g.pending_skill is None and g.players[0].hand_size == 5
    assert g.current_player.id == 1


def test_bonus_never_makes_hand_exceed_five_even_when_full():
    g = make_game()
    g.total = 5
    set_hand(g.players[0], [5, 1, 1], ["double", "reverse"])   # 合計 5
    force_skill(g, "assign")
    rules.play_number(g, 0, 0)
    assert g.players[0].hand_size == 5 and len(g.players[0].skills) == 3


def test_bonus_not_for_zero_or_non_multiples_or_explosion():
    g = make_game()
    set_hand(g.players[0], [4, 1, 1, 1, 1])
    force_skill(g, "double")
    rules.play_number(g, 0, 0)
    assert g.players[0].skills == []
    g2 = make_game(bomb=20)
    g2.total = 15
    set_hand(g2.players[0], [5, 1, 1], [])
    force_skill(g2, "double")
    rules.play_number(g2, 0, 0)                                # 爆炸且無護盾
    assert g2.phase == PHASE_OVER and g2.players[0].skills == []


def test_bonus_never_draws_shield_for_player_who_used_it():
    g = make_game()
    g.players[0].shield_used = True
    g.total = 5
    set_hand(g.players[0], [5, 1, 1], [])
    calls = force_skill(g, "double")
    rules.play_number(g, 0, 0)
    assert calls == [True]
    g2 = make_game()
    g2.total = 5
    set_hand(g2.players[0], [5, 1, 1], [])
    calls2 = force_skill(g2, "double")
    rules.play_number(g2, 0, 0)
    assert calls2 == [False]


# ================================================================ 非法操作
def test_illegal_operations_show_messages():
    g = make_game()
    e = expect_error("not_your_turn", rules.play_number, g, 1, 0)
    assert "輪" in e.message
    expect_error("no_card_selected", rules.play_number, g, 0, None)
    expect_error("invalid_card", rules.play_number, g, 0, 99)
    expect_error("no_skill_selected", rules.use_skill, g, 0, None)
    expect_error("invalid_skill", rules.use_skill, g, 0, 0)       # 沒有技能牌
    expect_error("not_your_turn", rules.use_skill, g, 2, 0)


def test_actions_blocked_while_shield_prompt_pending():
    g = make_game(bomb=20)
    g.total = 19
    set_hand(g.players[0], [3, 1, 1], ["shield"])
    rules.play_number(g, 0, 0)
    expect_error("need_shield_answer", rules.play_number, g, 0, 0)
    expect_error("need_shield_answer", rules.use_skill, g, 0, 0)


def test_hand_limits_hold_over_long_random_like_play():
    g = make_game(bomb=100)
    force_skill(g, "double")
    for _ in range(60):
        if g.phase == PHASE_OVER:
            break
        p = g.current_player
        if g.phase == PHASE_BONUS:
            rules.resolve_bonus_skip(g, p.id)
        elif g.phase == PHASE_SHIELD:
            rules.resolve_shield(g, p.id, True)
        else:
            rules.play_number(g, p.id, 0)
        rules.check_invariants(g)
