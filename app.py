"""數字炸彈 — Flask 後端。

所有規則判定與出牌合法性都由後端(game/)執行,前端只送出操作、顯示結果。

API(JSON):
  POST /api/games                  建立遊戲
  GET  /api/games/<id>?viewer=<pid> 取得狀態(只顯示 viewer 的手牌)
  POST /api/games/<id>/actions     執行操作
回應皆為 {"state": {...}, "events": [...]};錯誤為 {"error": {"code","message"}}。
"""
import os
import threading
import uuid
from collections import OrderedDict

from flask import Flask, jsonify, request, send_from_directory

from game import ai, rules
from game.state import (
    MAX_PLAYERS,
    MIN_PLAYERS,
    PHASE_OVER,
    Game,
    RuleError,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=os.path.join(BASE_DIR, "static"), static_url_path="/static")
app.json.ensure_ascii = False

MAX_GAMES = 200
_games = OrderedDict()     # game_id -> {"game": Game, "hotseat": bool}
_lock = threading.RLock()


# ------------------------------------------------------------------
# 工具
# ------------------------------------------------------------------
def err(code, message, status=400):
    return jsonify({"error": {"code": code, "message": message}}), status


def _get(game_id):
    with _lock:
        entry = _games.get(game_id)
    if entry is None:
        raise RuleError("no_game", "找不到這局遊戲(伺服器可能已重新啟動),請重新開始。")
    return entry


def _int_or_none(v):
    if v is None or v == "":
        return None
    if isinstance(v, bool) or not isinstance(v, int):
        raise RuleError("bad_request", "參數格式錯誤。")
    return v


def _viewer(raw):
    if raw in (None, "", "null"):
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        raise RuleError("bad_request", "viewer 參數格式錯誤。")


def _filter_events(events, viewer_id):
    """事件預設公開;私有資訊(補到的牌、獎勵技能)只給該玩家看。"""
    out = []
    for ev in events:
        ev = dict(ev)
        priv = ev.pop("private", None)
        if priv and viewer_id is not None and viewer_id == ev.get("player_id"):
            ev["message"] = priv.get("message", ev["message"])
            ev["data"] = {**ev["data"], **{k: v for k, v in priv.items() if k != "message"}}
        out.append(ev)
    return out


def _payload(game_id, entry, viewer_id, events):
    g = entry["game"]
    state = g.to_dict(viewer_id)
    state["game_id"] = game_id
    state["hotseat"] = entry["hotseat"]
    return {"state": state, "events": _filter_events(events, viewer_id)}


# ------------------------------------------------------------------
# 頁面
# ------------------------------------------------------------------
@app.route("/")
def index():
    return send_from_directory(os.path.join(BASE_DIR, "static"), "index.html")


@app.route("/api/health")
def health():
    return jsonify({"ok": True})


# ------------------------------------------------------------------
# 遊戲 API
# ------------------------------------------------------------------
@app.errorhandler(RuleError)
def handle_rule_error(e):
    return err(e.code, e.message)


@app.route("/api/games", methods=["POST"])
def create_game():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("bad_request", "請傳送 JSON 資料。")
    players = data.get("players")
    if not isinstance(players, list) or not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
        return err("bad_players", f"玩家人數必須是 {MIN_PLAYERS}～{MAX_PLAYERS} 人。")
    cleaned, names = [], set()
    for i, p in enumerate(players):
        if not isinstance(p, dict):
            return err("bad_request", "玩家資料格式錯誤。")
        name = str(p.get("name", "")).strip()
        if not name:
            return err("bad_name", f"第 {i + 1} 位玩家名稱不可空白。")
        if len(name) > 12:
            return err("bad_name", f"玩家名稱「{name[:6]}…」太長(最多 12 字)。")
        if name in names:
            return err("bad_name", f"玩家名稱「{name}」重複。")
        names.add(name)
        cleaned.append({"name": name, "is_ai": bool(p.get("is_ai", False))})
    bomb = data.get("bomb")
    seed = data.get("seed")
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        return err("bad_request", "seed 必須是整數。")
    g = Game(cleaned, bomb, seed=seed)       # 炸彈值範圍由規則引擎驗證
    humans = sum(not p["is_ai"] for p in cleaned)
    entry = {"game": g, "hotseat": humans >= 2}
    game_id = uuid.uuid4().hex[:12]
    with _lock:
        _games[game_id] = entry
        while len(_games) > MAX_GAMES:
            _games.popitem(last=False)
    viewer = _viewer(data.get("viewer"))
    return jsonify(_payload(game_id, entry, viewer, g.pop_events()))


@app.route("/api/games/<game_id>", methods=["GET"])
def get_game(game_id):
    entry = _get(game_id)
    viewer = _viewer(request.args.get("viewer"))
    with _lock:
        return jsonify(_payload(game_id, entry, viewer, []))


@app.route("/api/games/<game_id>/actions", methods=["POST"])
def do_action(game_id):
    entry = _get(game_id)
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return err("bad_request", "請傳送 JSON 資料。")
    action = data.get("type")
    viewer = _viewer(data.get("viewer"))
    g = entry["game"]
    with _lock:
        g.events = []
        pid = _int_or_none(data.get("player_id"))
        if action == "ai_step":
            if g.phase == PHASE_OVER:
                raise RuleError("game_over", "遊戲已經結束,請重新開始新的一局。")
            if not g.current_player.is_ai:
                raise RuleError("not_ai_turn", "現在不是電腦玩家的回合。")
            ai.ai_step(g)
        else:
            if pid is None:
                raise RuleError("bad_request", "缺少 player_id。")
            if g.phase != PHASE_OVER and g.current_player.is_ai and pid == g.current_player.id:
                raise RuleError("not_human", "這是電腦玩家的回合,不能代為操作。")
            if action == "play_number":
                rules.play_number(g, pid, _int_or_none(data.get("number_index")))
            elif action == "use_skill":
                rules.use_skill(
                    g, pid,
                    _int_or_none(data.get("skill_index")),
                    _int_or_none(data.get("target_id")),
                )
            elif action == "shield":
                use = data.get("use")
                if not isinstance(use, bool):
                    raise RuleError("bad_request", "請明確選擇使用或不使用護盾。")
                rules.resolve_shield(g, pid, use)
            elif action == "bonus_swap":
                rules.resolve_bonus_swap(g, pid, data.get("kind"), _int_or_none(data.get("index")))
            elif action == "bonus_skip":
                rules.resolve_bonus_skip(g, pid)
            else:
                raise RuleError("bad_action", "未知的操作類型。")
        rules.check_invariants(g)
        events = g.pop_events()
        return jsonify(_payload(game_id, entry, viewer, events))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=False)
