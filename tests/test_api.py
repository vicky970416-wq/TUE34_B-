"""Flask API 測試:建局驗證、手牌隱藏、非法操作提示、整局流程。"""
from helpers import make_game  # noqa: F401

from app import app

client = app.test_client()


def create(players, bomb=50, seed=3, viewer=None):
    body = {"players": players, "bomb": bomb, "seed": seed}
    if viewer is not None:
        body["viewer"] = viewer
    return client.post("/api/games", json=body)


def act(gid, **body):
    return client.post(f"/api/games/{gid}/actions", json=body)


def three(ai=(False, True, True)):
    return [{"name": n, "is_ai": a} for n, a in zip(("甲", "乙", "丙"), ai)]


def test_health_and_index():
    assert client.get("/api/health").get_json() == {"ok": True}
    r = client.get("/")
    assert r.status_code == 200 and b"<canvas" in r.data
    r.close()


def test_create_validation_messages():
    cases = [
        ({"players": three()[:2], "bomb": 50}, "bad_players"),
        ({"players": three(), "bomb": 19}, "bad_bomb"),
        ({"players": three(), "bomb": 101}, "bad_bomb"),
        ({"players": three(), "bomb": "50"}, "bad_bomb"),
        ({"players": [{"name": "甲"}, {"name": "甲"}, {"name": "乙"}], "bomb": 50}, "bad_name"),
        ({"players": [{"name": " "}, {"name": "甲"}, {"name": "乙"}], "bomb": 50}, "bad_name"),
    ]
    for body, code in cases:
        r = client.post("/api/games", json=body)
        assert r.status_code == 400, body
        e = r.get_json()["error"]
        assert e["code"] == code and e["message"], body
    assert client.post("/api/games", data="x").status_code == 400


def test_state_hides_other_players_hands():
    d = create(three(), viewer=0).get_json()
    st = d["state"]
    for p in st["players"]:
        assert "hand_count" in p
        if p["id"] == 0:
            assert len(p["numbers"]) == 5 and p["skills"] == []
        else:
            assert "numbers" not in p and "skills" not in p
    assert st["deck"] == "∞" and st["limits"] == {"hand": 5, "skills": 3}
    d2 = create(three()).get_json()                       # 無 viewer:全部隱藏
    assert all("numbers" not in p for p in d2["state"]["players"])
    gid = d["state"]["game_id"]
    d3 = client.get(f"/api/games/{gid}?viewer=1").get_json()
    assert [p["id"] for p in d3["state"]["players"] if "numbers" in p] == [1]


def test_hotseat_flag_follows_human_count():
    assert create(three((False, True, True))).get_json()["state"]["hotseat"] is False
    assert create(three((False, False, True))).get_json()["state"]["hotseat"] is True


def test_illegal_actions_return_clear_errors():
    st = create(three((False, False, False)), viewer=0).get_json()["state"]
    gid, cur = st["game_id"], st["current_player_id"]
    other = [p["id"] for p in st["players"] if p["id"] != cur][0]
    cases = [
        (dict(type="play_number", player_id=other, number_index=0), "not_your_turn"),
        (dict(type="play_number", player_id=cur), "no_card_selected"),
        (dict(type="play_number", player_id=cur, number_index=9), "invalid_card"),
        (dict(type="use_skill", player_id=cur, skill_index=0), "invalid_skill"),
        (dict(type="shield", player_id=cur, use=True), "wrong_phase"),
        (dict(type="shield", player_id=cur, use="yes"), "bad_request"),
        (dict(type="bonus_swap", player_id=cur, kind="skill", index=0), "wrong_phase"),
        (dict(type="bonus_skip", player_id=cur), "wrong_phase"),
        (dict(type="skip_skill", player_id=cur), "bad_action"),     # 已移除:技能就是這回合的那張牌
        (dict(type="ai_step"), "not_ai_turn"),
        (dict(type="nope", player_id=cur), "bad_action"),
        (dict(type="play_number"), "bad_request"),
    ]
    for body, code in cases:
        r = act(gid, **body)
        assert r.status_code == 400, body
        e = r.get_json()["error"]
        assert e["code"] == code and e["message"], (body, e)
    assert client.get("/api/games/doesnotexist").status_code == 400


def test_cannot_act_for_ai_player():
    st = create(three((True, True, True))).get_json()["state"]
    gid, cur = st["game_id"], st["current_player_id"]
    r = act(gid, type="play_number", player_id=cur, number_index=0)
    assert r.get_json()["error"]["code"] == "not_human"


def test_play_returns_state_and_events():
    st = create(three((False, False, False)), viewer=None).get_json()["state"]
    gid, cur = st["game_id"], st["current_player_id"]
    r = act(gid, type="play_number", player_id=cur, number_index=0, viewer=cur).get_json()
    types = [e["type"] for e in r["events"]]
    assert types[0] == "card_played" and "refill" in types and "turn_start" in types
    assert r["state"]["total"] >= 1
    assert r["state"]["current_player_id"] != cur
    refill = [e for e in r["events"] if e["type"] == "refill"][0]
    assert "card" in refill["data"]                       # 本人看得到補到的牌


def _play_full_game(ai_flags, seed):
    players = [{"name": f"玩家{i}", "is_ai": a} for i, a in enumerate(ai_flags)]
    human_ids = None
    d = create(players, bomb=40, seed=seed).get_json()
    gid = d["state"]["game_id"]
    st = d["state"]
    for _ in range(3000):
        if st["phase"] == "game_over":
            return st
        cur = st["current_player_id"]
        cur_p = [p for p in st["players"] if p["id"] == cur][0]
        if cur_p["is_ai"]:
            r = act(gid, type="ai_step")
        else:
            st = client.get(f"/api/games/{gid}?viewer={cur}").get_json()["state"]
            me = [p for p in st["players"] if p["id"] == cur][0]
            if st["phase"] == "shield_prompt":
                r = act(gid, type="shield", player_id=cur, use=True)
            elif st["phase"] == "bonus_swap":
                r = act(gid, type="bonus_skip", player_id=cur)
            else:
                idx = min(range(len(me["numbers"])), key=lambda i: me["numbers"][i])
                r = act(gid, type="play_number", player_id=cur, number_index=idx)
        assert r.status_code == 200, r.get_json()
        st = r.get_json()["state"]
    raise AssertionError("API 整局未在 3000 步內結束")


def test_full_game_via_api_all_ai_and_mixed_then_restart():
    st = _play_full_game([True] * 4, seed=11)
    assert st["loser_id"] is not None and len(st["winner_ids"]) == 3
    gid = st["game_id"]
    r = act(gid, type="ai_step")
    assert r.get_json()["error"]["code"] == "game_over"
    st2 = _play_full_game([False, True, True, True, False], seed=12)     # 真人+電腦混合
    assert st2["phase"] == "game_over" and len(st2["winner_ids"]) == 4
    st3 = _play_full_game([True] * 8, seed=13)                           # 8 人局
    assert len(st3["winner_ids"]) == 7
    assert create(three()).status_code == 200                            # 重新開始新的一局


def _entry(gid):
    import app as appmod
    return appmod._games[gid]["game"]


def test_assign_via_api_requires_free_valid_target():
    st = create(three((False, False, False)), seed=21).get_json()["state"]
    gid, cur = st["game_id"], st["current_player_id"]
    g = _entry(gid)
    p = g.current_player
    p.numbers, p.skills = [1, 2, 3, 4], ["assign"]
    others = [q.id for q in g.players if q.id != cur]
    far = others[-1]                                   # 不一定是下一位
    for body, code in [
        (dict(type="use_skill", player_id=cur, skill_index=0), "need_target"),
        (dict(type="use_skill", player_id=cur, skill_index=0, target_id=cur), "cannot_assign_self"),
        (dict(type="use_skill", player_id=cur, skill_index=0, target_id=99), "no_player"),
    ]:
        r = act(gid, viewer=cur, **body)
        assert r.status_code == 400 and r.get_json()["error"]["code"] == code
    r = act(gid, type="use_skill", player_id=cur, skill_index=0, target_id=far, viewer=cur)
    assert r.status_code == 200
    d = r.get_json()
    assert far in d["state"]["assigned_ids"] or d["state"]["current_player_id"] == far
    assert any(e["type"] == "assign" for e in d["events"])


def test_bonus_choice_via_api_swap_and_skip_and_pending_visibility():
    st = create(three((False, False, False)), bomb=80, seed=22).get_json()["state"]
    gid, cur = st["game_id"], st["current_player_id"]
    g = _entry(gid)
    p = g.current_player
    g.total = 5
    p.numbers, p.skills = [5, 1], ["double", "reverse", "assign"]
    g.deck.draw_skill = lambda exclude_shield=False: "shield"
    d = act(gid, type="play_number", player_id=cur, number_index=0, viewer=cur).get_json()
    assert d["state"]["phase"] == "bonus_swap" and d["state"]["pending_skill"] == "shield"
    other = [q.id for q in g.players if q.id != cur][0]
    seen_by_other = client.get(f"/api/games/{gid}?viewer={other}").get_json()["state"]
    assert seen_by_other["pending_skill"] is None
    r = act(gid, type="bonus_swap", player_id=cur, kind="number", index=0)
    assert r.get_json()["error"]["code"] == "cannot_discard_number"
    r = act(gid, type="bonus_swap", player_id=cur, kind="skill", index=0, viewer=cur)
    d = r.get_json()
    assert d["state"]["phase"] == "action" and d["state"]["current_player_id"] != cur
    me = [q for q in client.get(f"/api/games/{gid}?viewer={cur}").get_json()["state"]["players"] if q["id"] == cur][0]
    assert me["skills"][0] == "shield" and me["shield_used"] is False


def test_state_exposes_shield_used_and_play_counts():
    st = create(three()).get_json()["state"]
    assert all(p["shield_used"] is False for p in st["players"])
    assert st["plays_total"] == 1 and st["plays_remaining"] == 1 and st["skill_used_turn"] is False
