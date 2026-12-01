import random
import sys
import io
import contextlib
from collections import Counter

# =========================
# 遊戲設定
# =========================

SKILLS = {
    "護盾": 3,
    "倒退": 3,
    "重抽": 3,
    "雙倍": 2,
    "反轉": 2,
    "指定": 2,
}

# True 時所有輸入改成隨機選擇，給 simulate_game() 使用
AUTO_MODE = False


# =========================
# 輸入工具
# =========================

def ask_number(prompt, minimum, maximum):
    if AUTO_MODE:
        return random.randint(minimum, maximum)

    while True:
        try:
            value = int(input(prompt))
            if minimum <= value <= maximum:
                return value
            print(f"請輸入 {minimum}～{maximum} 之間的數字！")
        except ValueError:
            print("請輸入有效的數字！")


def ask_yes(prompt):
    if AUTO_MODE:
        return random.random() < 0.7
    return input(prompt).strip().lower() == "y"


# =========================
# 牌組建立
# =========================

def create_decks():
    number_deck = [i for i in range(1, 11) for _ in range(4)]

    skill_deck = []
    for skill, count in SKILLS.items():
        skill_deck.extend([skill] * count)

    random.shuffle(number_deck)
    random.shuffle(skill_deck)

    return number_deck, skill_deck


# =========================
# 數字牌抽取（牌庫空了就把棄牌堆洗回去）
# =========================

def draw_number(player, g):
    if not g["number_deck"]:
        if not g["discard_pile"]:
            print("數字牌已經用完！")
            return None

        g["number_deck"].extend(g["discard_pile"])
        g["discard_pile"].clear()
        random.shuffle(g["number_deck"])
        print("數字牌重新洗牌！")

    card = g["number_deck"].pop()
    player["numbers"].append(card)
    return card


# =========================
# 技能牌抽取
# 修正：移除「抽技能必須棄一張數字牌」的條件
# =========================

def draw_skill(player, g):
    if not g["skill_deck"]:
        print("技能牌已經抽完！")
        return

    if len(player["skills"]) >= 3:
        print("技能牌已達持有上限！")
        return

    skill = g["skill_deck"].pop()
    player["skills"].append(skill)
    print(f"獲得技能牌：【{skill}】！")


# =========================
# 顯示玩家手牌
# =========================

def show_hand(player):
    print("\n目前手牌：")
    print("數字牌：", player["numbers"])
    print("技能牌：", player["skills"])
    print("護盾使用狀態：",
          "已使用" if player["shield_used"] else "尚未使用")


# =========================
# 使用技能牌
# 回傳：(double, forced_card)
# 總數、方向、指定狀態直接寫在 g 裡
# =========================

def use_skill(player, g):
    double = False
    forced_card = None

    if not player["skills"]:
        return double, forced_card

    show_hand(player)

    # 輸入錯誤會重新輸入，不再直接放棄
    choice = ask_number(
        "\n是否使用技能牌？(輸入技能牌編號，0代表不使用)：",
        0,
        len(player["skills"])
    )

    if choice == 0:
        return double, forced_card

    skill = player["skills"][choice - 1]

    # 護盾只能在爆炸時使用：不消耗牌、不浪費技能機會
    if skill == "護盾":
        print("護盾只能在自己即將爆炸時使用，本回合不使用技能。")
        return double, forced_card

    if skill == "重抽":
        if not player["numbers"]:
            print("沒有數字牌可以重抽！")
            return double, forced_card

        print("目前數字牌：", player["numbers"])
        index = ask_number(
            "選擇要重抽的牌編號：",
            1,
            len(player["numbers"])
        )
        old_card = player["numbers"][index - 1]

        # 先抽新牌，抽得到才棄舊牌
        new_card = draw_number(player, g)
        if new_card is None:
            print("牌庫已空，無法重抽！")
            return double, forced_card

        player["numbers"].remove(old_card)
        g["discard_pile"].append(old_card)
        forced_card = new_card
        print(f"棄掉數字牌 {old_card}，重抽獲得：{new_card}，必須使用！")

    elif skill == "倒退":
        g["total"] = max(0, g["total"] - 5)
        print(f"總數減少 5，目前總數：{g['total']}")

    elif skill == "雙倍":
        double = True
        print("下一張數字牌效果加倍！")

    elif skill == "反轉":
        g["direction"] *= -1
        print("出牌方向反轉！")

    elif skill == "指定":
        g["forced_next"] = True
        print("下一位玩家必須連續出兩張牌！")

    # 技能真正生效才移除
    player["skills"].pop(choice - 1)
    g["skill_used"][skill] += 1
    print(f"\n使用技能：【{skill}】")

    return double, forced_card


# =========================
# 進行一位玩家的回合
# 回傳 True 代表有人爆炸、遊戲結束
# =========================

def play_turn(g):
    player = g["players"][g["current"]]

    print("\n" + "=" * 35)
    print(f"輪到玩家：{player['name']}")
    print(f"目前總數：{g['total']}")
    print(f"炸彈數字：{g['bomb']}")
    print("=" * 35)

    show_hand(player)

    # 先決定本回合要出幾張（吃到上一位玩家的「指定」），
    # 再使用技能，這樣自己用的指定才會留給下一位
    plays = 2 if g["forced_next"] else 1
    g["forced_next"] = False

    double, forced_card = use_skill(player, g)

    print(f"\n本回合需要出牌：{plays} 張")

    for turn in range(plays):
        print(f"\n--- 第 {turn + 1} 張牌 ---")
        show_hand(player)

        # 重抽的牌必須強制使用
        if forced_card is not None:
            card = forced_card
            player["numbers"].remove(card)
            forced_card = None
        else:
            if not player["numbers"]:
                draw_number(player, g)

            # 沒牌時跳過，不直接結束遊戲
            if not player["numbers"]:
                print("沒有數字牌可以使用，本回合跳過！")
                break

            choice = ask_number(
                "請選擇數字牌編號：",
                1,
                len(player["numbers"])
            )
            card = player["numbers"].pop(choice - 1)

        # 雙倍效果
        value = card * 2 if double else card
        double = False

        print(f"\n打出數字牌：{card}")
        if value != card:
            print(f"雙倍效果！實際增加：{value}")

        g["total"] += value
        g["discard_pile"].append(card)      # 打出的牌進棄牌堆
        print(f"目前總數：{g['total']}")

        # 立即補牌
        draw_number(player, g)

        # 先判定炸彈
        if g["total"] >= g["bomb"]:
            print("\n!!! 炸彈引爆 !!!")

            if "護盾" in player["skills"] and not player["shield_used"]:
                if ask_yes(f"{player['name']} 是否使用護盾？(y/n)："):
                    player["skills"].remove("護盾")
                    player["shield_used"] = True
                    g["skill_used"]["護盾"] += 1

                    # 把這張牌的點數扣回，下一位才不會必定爆炸
                    g["total"] -= value

                    print("\n護盾發動成功！")
                    print("本次爆炸被抵消，這張牌的點數也被扣回！")
                    print(f"總數回到：{g['total']}")
                    continue

            print(f"\n玩家【{player['name']}】爆炸！")
            print("遊戲結束！")
            print("\n===== 獲勝玩家 =====")

            # 用索引比較，不再比較整個 dict
            for i, other in enumerate(g["players"]):
                if i != g["current"]:
                    print(f"恭喜 {other['name']} 獲勝！")

            g["loser"] = g["current"]
            return True

        # 沒爆炸才抽技能
        if g["total"] > 0 and g["total"] % 10 == 0:
            print("\n總數達到10的倍數！")
            draw_skill(player, g)

    return False


# =========================
# 建立新遊戲 / 執行遊戲
# =========================

def new_game(names, bomb):
    number_deck, skill_deck = create_decks()

    players = [
        {"name": name, "numbers": [], "skills": [], "shield_used": False}
        for name in names
    ]

    g = {
        "players": players,
        "number_deck": number_deck,
        "skill_deck": skill_deck,
        "discard_pile": [],
        "bomb": bomb,
        "total": 0,
        "direction": 1,
        "current": 0,
        "forced_next": False,
        "loser": None,
        "skill_used": Counter(),
    }

    # 發牌
    for player in players:
        for _ in range(5):
            draw_number(player, g)

    # 隨機決定順序，模擬猜拳決定出牌順序
    random.shuffle(players)

    return g


def run_game(g, max_turns=None):
    turns = 0
    while True:
        exploded = play_turn(g)
        turns += 1

        if exploded:
            return g["loser"], turns

        if max_turns is not None and turns >= max_turns:
            return None, turns     # 超過回合上限，視為卡住

        g["current"] = (g["current"] + g["direction"]) % len(g["players"])


# =========================
# 互動式遊戲
# =========================

def main():
    print("================================")
    print(" 數 字 炸 彈")
    print("================================")

    player_count = ask_number("請輸入玩家人數（3～8人）：", 3, 8)

    names = []
    for i in range(player_count):
        while True:
            name = input(f"請輸入第 {i + 1} 位玩家名稱：").strip()
            if not name:
                print("名稱不可空白！")
            elif name in names:
                print("名稱不可重複！")
            else:
                names.append(name)
                break

    bomb = ask_number("\n關主請設定炸彈數字（20～100）：", 20, 100)
    print(f"\n炸彈數字設定為：{bomb}")

    g = new_game(names, bomb)

    print("\n===== 出牌順序 =====")
    for i, player in enumerate(g["players"]):
        print(f"{i + 1}. {player['name']}")

    input("\n按 Enter 開始遊戲！")

    run_game(g)

    print("\n================================")
    print(" GAME OVER")
    print("================================")


# =========================
# 自動模擬（不需要人工輸入）
# =========================

def simulate_game(player_count=4, bomb=None, max_turns=2000):
    global AUTO_MODE
    AUTO_MODE = True
    try:
        if bomb is None:
            bomb = random.randint(20, 100)
        names = [f"P{i + 1}" for i in range(player_count)]
        g = new_game(names, bomb)

        with contextlib.redirect_stdout(io.StringIO()):
            loser, turns = run_game(g, max_turns)
    finally:
        AUTO_MODE = False

    return {
        "finished": loser is not None,
        "turns": turns,
        "loser": loser,
        "skill_used": g["skill_used"],
    }


def simulate_many(games_per_setting=300):
    for count in range(3, 9):
        total_turns = 0
        unfinished = 0
        skills = Counter()
        for _ in range(games_per_setting):
            r = simulate_game(count)
            total_turns += r["turns"]
            skills.update(r["skill_used"])
            if not r["finished"]:
                unfinished += 1

        print(f"{count} 人：平均 {total_turns / games_per_setting:.1f} 回合，"
              f"未