"""規則引擎:所有規則判定與出牌合法性都在這裡(由後端呼叫)。

一般回合只出「一張牌」:數字牌或技能牌擇一,出完回合立即結束。
被指定的玩家是例外:必須連續出兩張牌(數字+數字、數字+技能、技能+數字;不可技能+技能)。

每張牌的處理順序:
  效果 →(數字牌/倒退)爆炸判定 → 護盾 → 逢十獎勵 → 一般補牌(只有數字牌,且補到手牌 5 張為止)
護盾是爆炸判定時的反應式技能(每位玩家一局最多成功使用一次),不占技能額度。
"""
from .deck import SKILL_ZH
from .state import (
    FOG_TURNS,
    MAX_HAND,
    MAX_SKILLS,
    PHASE_ACTION,
    PHASE_BONUS,
    PHASE_OVER,
    PHASE_SHIELD,
    RuleError,
)


# ------------------------------------------------------------------
# 驗證工具
# ------------------------------------------------------------------
def _require(g, pid, phase):
    """確認是該玩家的回合且處於指定階段,回傳玩家。"""
    if g.phase == PHASE_OVER:
        raise RuleError("game_over", "遊戲已經結束,請重新開始新的一局。")
    p = g.current_player
    if pid != p.id:
        raise RuleError("not_your_turn", "還沒輪到你!")
    if g.phase != phase:
        if g.phase == PHASE_SHIELD:
            raise RuleError("need_shield_answer", "總數已達炸彈值,請先決定是否使用護盾。")
        if g.phase == PHASE_BONUS:
            raise RuleError("need_bonus_choice", "請先決定逢十獎勵:換掉一張技能牌,或放棄獎勵。")
        raise RuleError("wrong_phase", "現在不能執行這個操作。")
    return p


def _valid_index(value, length):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value < length
    )


def check_invariants(g):
    """檢查不合法狀態;違反時丟出 AssertionError(測試與模擬使用)。"""
    for p in g.players:
        assert len(p.skills) <= MAX_SKILLS, f"{p.name} 技能牌超過 {MAX_SKILLS} 張"
        assert p.hand_size <= MAX_HAND, f"{p.name} 手牌超過 {MAX_HAND} 張"
        assert all(isinstance(c, int) and 1 <= c <= 10 for c in p.numbers), "數字牌超出 1～10"
        assert all(s in SKILL_ZH for s in p.skills), "出現未知技能牌"
    assert g.total >= 0, "總數為負"
    if g.phase == PHASE_ACTION:
        assert len(g.current_player.numbers) >= 1, "輪到的玩家沒有數字牌可打"
        assert g.plays_remaining in (1, 2)


# ------------------------------------------------------------------
# 數字牌
# ------------------------------------------------------------------
def play_number(g, pid, number_index):
    p = _require(g, pid, PHASE_ACTION)
    if number_index is None:
        raise RuleError("no_card_selected", "請先選擇一張數字牌。")
    if not _valid_index(number_index, len(p.numbers)):
        raise RuleError("invalid_card", "選擇的數字牌不存在。")

    card = p.numbers.pop(number_index)
    value = card * 2 if g.double_active else card
    doubled = g.double_active
    g.double_active = False   # 雙倍只加倍「使用後的下一張數字牌」
    g.play_kind = "number"

    g.total += value
    if doubled:
        msg = f"【{p.name}】打出 {card}(雙倍 → +{value}),總數 {g.shown(g.total)}"
    else:
        msg = f"【{p.name}】打出 {card},總數 {g.shown(g.total)}"
    g.emit("card_played", msg, p, card=card, value=value, doubled=doubled, total=g.shown_data(g.total))

    _check_explosion(g, p)


# ------------------------------------------------------------------
# 技能牌
# ------------------------------------------------------------------
def use_skill(g, pid, skill_index, target_id=None):
    p = _require(g, pid, PHASE_ACTION)
    if g.skill_used_turn:
        raise RuleError("skill_not_allowed", "每回合最多使用一張技能牌(指定回合也一樣)。")
    if skill_index is None:
        raise RuleError("no_skill_selected", "請先選擇一張技能牌。")
    if not _valid_index(skill_index, len(p.skills)):
        raise RuleError("invalid_skill", "選擇的技能牌不存在。")
    skill = p.skills[skill_index]
    if skill == "shield":
        raise RuleError("shield_reactive", "護盾只能在總數達到炸彈值時使用,無法主動發動。")
    target = None
    if skill == "assign":
        if target_id is None:
            raise RuleError("need_target", "請選擇要指定的玩家。")
        if target_id == p.id:
            raise RuleError("cannot_assign_self", "不能指定自己。")
        target = g.player_by_id(target_id)   # 找不到會丟 no_player

    # 技能牌離手(使用技能不補牌),再處理效果
    p.skills.pop(skill_index)
    g.skill_used_turn = True
    g.play_kind = "skill"
    g.emit("skill_used", f"【{p.name}】使用技能【{SKILL_ZH[skill]}】", p, skill=skill)

    if skill == "redraw":
        kind, new = g.deck.draw_any(exclude_shield=p.shield_used)
        if kind == "number":
            p.numbers.append(new)
            label = f"數字牌 {new}"
        else:
            p.skills.insert(skill_index, new)   # 新牌直接替換原本的重抽牌位置
            label = f"技能牌【{SKILL_ZH[new]}】"
        g.emit(
            "redraw", f"【{p.name}】重抽了一張新牌(留在手牌中)", p,
            private={"message": f"重抽獲得{label}", "kind": kind, "card": new},
        )
    elif skill == "rewind":
        before = g.total
        g.total = max(0, g.total - 5)
        g.emit("rewind", f"總數 {g.shown(before)} → {g.shown(g.total)}", p,
               before=g.shown_data(before), after=g.shown_data(g.total))
        _check_explosion(g, p)      # 總數改變 → 重新爆炸判定
        return
    elif skill == "double":
        g.double_active = True
        g.emit("double", f"【{p.name}】使用後的下一張數字牌效果加倍", p)
    elif skill == "reverse":
        g.direction *= -1
        g.emit("reverse", f"出牌方向反轉({'順時針' if g.direction == 1 else '逆時針'})", p,
               direction=g.direction)
    elif skill == "assign":
        g.assigned_ids.add(target.id)     # 重複被指定不累積
        g.emit("assign", f"【{p.name}】指定【{target.name}】下回合必須連出兩張牌", p,
               target_id=target.id)

    elif skill == "fog":
        g.fog_until = g.turn_count + FOG_TURNS
        g.emit("fog", f"【{p.name}】投出迷霧彈,接下來 {FOG_TURNS} 回合看不到總數", p)

    _finish_play(g, p)


# ------------------------------------------------------------------
# 爆炸 / 護盾
# ------------------------------------------------------------------
def _can_use_shield(p):
    return "shield" in p.skills and not p.shield_used


def _check_explosion(g, p):
    if g.total >= g.bomb:
        g.fog_until = 0      # 觸發引爆判定時迷霧散去
        g.emit("bomb_check", f"總數 {g.total} 達到炸彈值 {g.bomb}!", p)
        if _can_use_shield(p):
            g.phase = PHASE_SHIELD
            g.emit("shield_available", f"【{p.name}】持有護盾,是否使用?", p)
            return
        _explode(g, p)
        return
    _check_bonus(g, p)


def resolve_shield(g, pid, use):
    p = _require(g, pid, PHASE_SHIELD)
    if use:
        p.skills.remove("shield")      # 成功抵擋後立即棄置
        p.shield_used = True           # 每位玩家一局最多一次
        g.emit(
            "shield_used",
            f"【{p.name}】使用護盾,抵擋了這次爆炸!總數仍為 {g.total}(≥ 炸彈值)",
            p,
        )
        g.phase = PHASE_ACTION
        _check_bonus(g, p)             # 總數是 10 的倍數時,仍要觸發逢十獎勵
    else:
        _explode(g, p)


def _explode(g, p):
    """引爆:假炸彈不扣血;真炸彈扣 1 血。有人血量歸零才結束,否則總數歸零繼續。"""
    if g.fake_rng.random() < g.fake_chance:
        g.emit("fake_bomb", f"✅ 假炸彈!警報解除,【{p.name}】沒有扣血", p)
    else:
        p.hp -= 1
        g.emit("explosion", f"💥 炸彈爆炸!【{p.name}】扣 1 血(剩 {p.hp})", p,
               hp=p.hp, lethal=p.hp <= 0)
        if p.hp <= 0:
            g.phase = PHASE_OVER
            g.loser_id = p.id
            g.winner_ids = [q.id for q in g.players if q.id != p.id]
            names = "、".join(q.name for q in g.players if q.id != p.id)
            g.emit("game_over", f"獲勝玩家:{names}", None, loser_id=p.id, winner_ids=g.winner_ids)
            return
    g.total = 0
    g.safe_plays = 0
    g.emit("bomb_reset", "炸彈重置,總數歸零", p)
    _refill(g, p)
    g.play_kind = None
    g.phase = PHASE_ACTION
    end_turn(g)       # 引爆者的回合立即結束(指定回合的第二張免出)


# ------------------------------------------------------------------
# 逢十獎勵
# ------------------------------------------------------------------
def _check_bonus(g, p):
    """總數變成 10 的倍數(0 不算)時發放技能牌。"""
    if g.total > 0 and g.total % 10 == 0:
        g.emit("bonus_triggered", f"總數 {g.shown(g.total)} 是 10 的倍數 — 逢十獎勵!", p)
        # 已用過護盾的玩家不會抽到護盾(等於重抽其他技能牌)
        skill = g.deck.draw_skill(exclude_shield=p.shield_used)
        if len(p.skills) < MAX_SKILLS:
            # 出牌/技能牌離手後手牌至多 4 張,所以直接取得不會超過 5 張
            assert p.hand_size < MAX_HAND, "逢十獎勵時手牌已滿(不應發生)"
            p.skills.append(skill)
            g.emit(
                "bonus_granted", f"【{p.name}】獲得一張技能牌", p,
                private={"message": f"你獲得技能牌【{SKILL_ZH[skill]}】", "skill": skill},
            )
        else:
            # 技能牌已滿 3 張:先讓玩家看到新牌,由玩家決定換掉一張技能牌或放棄
            g.pending_skill = skill
            g.phase = PHASE_BONUS
            g.emit("bonus_choice", f"【{p.name}】技能牌已滿,可選擇換掉一張技能牌或放棄獎勵", p)
            return
    _finish_play(g, p)


def resolve_bonus_swap(g, pid, kind, index):
    p = _require(g, pid, PHASE_BONUS)
    if kind == "number":
        raise RuleError("cannot_discard_number", "不能丟棄數字牌來換取技能牌,請選擇一張技能牌,或放棄獎勵。")
    if kind != "skill" or index is None:
        raise RuleError("no_card_selected", "請選擇要換掉的技能牌,或選擇放棄獎勵。")
    if not _valid_index(index, len(p.skills)):
        raise RuleError("invalid_skill", "選擇的技能牌不存在。")
    old = p.skills[index]
    new = g.pending_skill
    p.skills[index] = new
    g.pending_skill = None
    g.emit(
        "bonus_swapped", f"【{p.name}】換掉一張技能牌,獲得新技能牌", p,
        private={"message": f"你丟棄【{SKILL_ZH[old]}】,換得【{SKILL_ZH[new]}】", "old": old, "skill": new},
    )
    g.phase = PHASE_ACTION
    _finish_play(g, p)


def resolve_bonus_skip(g, pid):
    p = _require(g, pid, PHASE_BONUS)
    g.pending_skill = None      # 放棄:新技能牌不會加入手牌
    g.emit("bonus_declined", f"【{p.name}】放棄了逢十獎勵", p)
    g.phase = PHASE_ACTION
    _finish_play(g, p)


# ------------------------------------------------------------------
# 一張牌處理完畢 → 一般補牌 → 第二張或換人
# ------------------------------------------------------------------
def _refill(g, p):
    # 只有打出數字牌才補一張,且手牌不得超過 5 張
    if g.play_kind == "number" and p.hand_size < MAX_HAND:
        new_card = g.deck.draw_number()
        p.numbers.append(new_card)
        g.emit(
            "refill", f"【{p.name}】補了一張數字牌", p,
            private={"message": f"你補到數字牌 {new_card}", "card": new_card},
        )


def _finish_play(g, p):
    if g.play_kind == "number":
        g.safe_plays += 1
    _refill(g, p)      # 所有特殊效果處理完後才補牌
    g.play_kind = None
    g.plays_remaining -= 1
    if g.plays_remaining > 0:
        g.phase = PHASE_ACTION
        g.emit("second_play", f"【{p.name}】還需再出 1 張牌", p)
    else:
        end_turn(g)


def end_turn(g):
    g.double_active = False
    # 指定回合:以回合開始時的方向決定下一位,反轉從下一位玩家起生效
    direction = g.turn_direction if g.plays_total == 2 else g.direction
    g.current = g.next_index(direction)
    g.start_turn()
