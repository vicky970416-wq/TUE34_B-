"""遊戲狀態資料結構與序列化(含依檢視者隱藏手牌)。"""
import random
from dataclasses import dataclass, field

from .deck import Deck, SKILL_ZH

MIN_PLAYERS, MAX_PLAYERS = 3, 8
MIN_BOMB, MAX_BOMB = 20, 100
INITIAL_NUMBERS = 5
MAX_HAND = 5      # 數字牌 + 技能牌合計上限
MAX_SKILLS = 3    # 技能牌上限
MAX_HP = 3        # 每位玩家血量
FAKE_CHANCE = 0.2 # 爆炸時是假炸彈的機率
FOG_TURNS = 3     # 迷霧彈持續的後續回合數

PHASE_ACTION = "action"          # 等待出技能/出數字牌
PHASE_SHIELD = "shield_prompt"   # 等待是否使用護盾
PHASE_BONUS = "bonus_swap"       # 等待逢十獎勵換牌
PHASE_OVER = "game_over"


class RuleError(Exception):
    """非法操作。code 供程式判斷,message 為給玩家看的繁體中文提示。"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass
class Player:
    id: int
    name: str
    is_ai: bool = False
    numbers: list = field(default_factory=list)
    skills: list = field(default_factory=list)
    shield_used: bool = False      # 每位玩家一局最多成功使用一次護盾
    hp: int = MAX_HP

    @property
    def hand_size(self):
        return len(self.numbers) + len(self.skills)


class Game:
    def __init__(self, players, bomb, seed=None, shuffle_order=True,
                 hp=MAX_HP, fake_chance=FAKE_CHANCE):
        """players: [{"name":str, "is_ai":bool}, ...](依開局設定順序)。"""
        if not (MIN_PLAYERS <= len(players) <= MAX_PLAYERS):
            raise RuleError("bad_players", f"玩家人數必須是 {MIN_PLAYERS}～{MAX_PLAYERS} 人")
        if not isinstance(bomb, int) or isinstance(bomb, bool) or not (MIN_BOMB <= bomb <= MAX_BOMB):
            raise RuleError("bad_bomb", f"炸彈值必須是 {MIN_BOMB}～{MAX_BOMB} 的整數")

        self.seed = seed
        self.deck = Deck(seed)
        self.ai_rng = random.Random(f"{seed}-ai")
        self.bomb = bomb
        self.max_hp = hp
        self.fake_chance = fake_chance
        self.fake_rng = random.Random(None if seed is None else f"{seed}-fake")
        self.safe_plays = 0               # 上次爆炸後安全打出的數字牌張數(指示燈)
        self.fog_until = 0                # 迷霧持續到第幾回合
        self.total = 0
        self.direction = 1
        self.players = [
            Player(id=i, name=p["name"], is_ai=bool(p.get("is_ai", False)), hp=hp)
            for i, p in enumerate(players)
        ]
        if shuffle_order:  # 沿用原程式:開局隨機決定出牌順序
            self.deck.rng.shuffle(self.players)
        for p in self.players:
            p.numbers = [self.deck.draw_number() for _ in range(INITIAL_NUMBERS)]

        self.current = 0
        self.phase = PHASE_ACTION
        self.turn_count = 0
        self.double_active = False
        self.plays_remaining = 1
        self.skill_used_turn = False      # 本回合是否已用過一張技能牌
        self.play_kind = None             # 目前處理中的牌:"number" / "skill"
        self.plays_total = 1              # 本回合需出幾張(指定回合為 2)
        self.turn_direction = 1           # 回合開始時的方向
        self.assigned_ids = set()         # 被指定的玩家(不累積次數)
        self.pending_skill = None
        self.loser_id = None
        self.winner_ids = []
        self.events = []
        self.log = []
        self.start_turn()

    # ---- 查詢 ----
    @property
    def current_player(self):
        return self.players[self.current]

    @property
    def fogged(self):
        return self.turn_count <= self.fog_until

    def shown(self, value):
        """給公開訊息用:迷霧中不透露總數。"""
        return "??" if self.fogged else value

    def shown_data(self, value):
        return None if self.fogged else value

    def player_by_id(self, pid):
        for p in self.players:
            if p.id == pid:
                return p
        raise RuleError("no_player", "找不到這位玩家")

    def next_index(self, direction=None):
        d = self.direction if direction is None else direction
        return (self.current + d) % len(self.players)

    # ---- 事件 ----
    def emit(self, type_, message, player=None, private=None, **data):
        ev = {
            "type": type_,
            "player_id": None if player is None else player.id,
            "message": message,
            "data": data,
        }
        if private:
            ev["private"] = private
        self.events.append(ev)
        self.log.append(message)
        del self.log[:-60]

    def pop_events(self):
        evs, self.events = self.events, []
        return evs

    # ---- 回合 ----
    def start_turn(self):
        self.turn_count += 1
        if self.fog_until and self.turn_count == self.fog_until + 1:
            self.fog_until = 0
            self.emit("fog_cleared", f"迷霧散去,目前總數 {self.total}")
        p = self.current_player
        self.double_active = False          # 雙倍效果不跨回合
        self.skill_used_turn = False
        self.play_kind = None
        self.phase = PHASE_ACTION
        self.turn_direction = self.direction
        if p.id in self.assigned_ids:
            self.plays_remaining = 2
            self.assigned_ids.discard(p.id)  # 不論被指定幾次,只需連出兩張
            self.emit("assigned_turn", f"【{p.name}】被指定,本回合必須連續出兩張牌!", p)
        else:
            self.plays_remaining = 1
        self.plays_total = self.plays_remaining
        self.emit("turn_start", f"輪到【{p.name}】", p)

    # ---- 序列化 ----
    def to_dict(self, viewer_id=None):
        cur = self.current_player
        players = []
        for p in self.players:
            d = {
                "id": p.id,
                "name": p.name,
                "is_ai": p.is_ai,
                "number_count": len(p.numbers),
                "skill_count": len(p.skills),
                "hand_count": p.hand_size,
                "shield_used": p.shield_used,
                "hp": p.hp,
            }
            if viewer_id is not None and p.id == viewer_id:
                d["numbers"] = list(p.numbers)
                d["skills"] = list(p.skills)
            players.append(d)
        pending = None
        if self.phase == PHASE_BONUS and viewer_id == cur.id:
            pending = self.pending_skill
        return {
            "phase": self.phase,
            "total": None if self.fogged else self.total,
            "remaining": None if self.fogged else max(0, self.bomb - self.total),
            "fogged": self.fogged,
            "fog_left": self.fog_until - self.turn_count + 1 if self.fogged else 0,
            "safe_plays": self.safe_plays,
            "max_hp": self.max_hp,
            "bomb": self.bomb,
            "ratio": None if self.fogged else self.total / self.bomb,
            "direction": self.direction,
            "turn_order": [p.id for p in self.players],
            "current_player_id": cur.id,
            "turn_count": self.turn_count,
            "players": players,
            "double_active": self.double_active,
            "plays_remaining": self.plays_remaining,
            "plays_total": self.plays_total,
            "skill_used_turn": self.skill_used_turn,
            "assigned_ids": sorted(self.assigned_ids),
            "pending_skill": pending,
            "bonus_pending": self.phase == PHASE_BONUS,
            "limits": {"hand": MAX_HAND, "skills": MAX_SKILLS},
            "deck": "∞",
            "loser_id": self.loser_id,
            "winner_ids": list(self.winner_ids),
            "skill_zh": SKILL_ZH,
            "log": list(self.log[-30:]),
        }
