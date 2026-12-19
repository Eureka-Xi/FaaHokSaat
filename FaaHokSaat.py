"""
化学杀 7t-kill.py
作者: eureka (SSOJ)
TODO: Django

配置文件目录（userdata 与 7t-kill.py 平行，缺失会自动创建）:
userdata/
├─builds/
│  ├─build1/ ca1.txt ... ca20.txt
│  ├─build2/ ca1.txt ... ca20.txt
│  └─build3/ ca1.txt ... ca20.txt
├─items/
│  ├─ca_H2.txt; ca_O2.txt; ... ; ca_Negate_.txt
│  └─pack_1_rds_命运之开端.txt
└─new_build.txt
"""

import copy
import random
from pathlib import Path

# ────────────────────────────── 路径与常量 ──────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
USERDATA = BASE_DIR / "userdata"
BUILDS_DIR = USERDATA / "builds"
ITEMS_DIR = USERDATA / "items"

INITIAL_HP = 5
MAX_HAND = 3
BUILD_SIZE = 20
INITIAL_DRAW = 3

H2_EXPLODE_CHANCE = 0.5
CO_EXPLODE_CHANCE = 0.25
CO_POISON_CHANCE = 0.75

DECK_LIST = [
    "H2", "H2", "O2", "O2", "H2O", "C", "C", "CO2", "CO2", "CO",
    "无懈可击_", "酒精灯_", "酒精灯_", "酒精灯_", "开窗通风_", "开窗通风_",
]

# 构筑页缺失 caN.txt 时的默认卡组（20 张，同名 ≤3）
DEFAULT_DECK = [
    "H2", "H2", "H2O", "H2O", "C", "C",
    "O2", "O2", "CO2", "CO2", "酒精灯_", "酒精灯_",
    "开窗通风_", "开窗通风_", "开窗通风_",
    "CO", "CO", "无懈可击_", "无懈可击_", "H2",
]


# ────────────────────────────── 文件读写（缺则新建默认值） ──────────────────────────────
def write_text(path: Path, text: str) -> None:
    """写入文本，自动创建父目录。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read_text(path: Path, default: str | None = None) -> str:
    """
    读取文本。
    - 文件存在：直接返回内容。
    - 文件不存在且给了 default：写入 default 并返回。
    - 文件不存在且没给 default：抛 FileNotFoundError。
    """
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    if default is None:
        raise FileNotFoundError(path)
    write_text(path, default)
    return default


def read_int(path: Path, default: int = 0) -> int:
    """读取整数，缺文件按默认值创建。"""
    return int(read_text(path, str(default)).strip())


def write_int(path: Path, value: int) -> None:
    write_text(path, str(value))


def read_build_card(build_no: str, idx: int) -> str:
    """读 buildX/caN.txt，缺文件用 DEFAULT_DECK 的对应卡填充。"""
    path = BUILDS_DIR / f"build{build_no}" / f"ca{idx}.txt"
    return read_text(path, DEFAULT_DECK[idx - 1]).strip()


def add_to_collection(card_name: str) -> None:
    """往图鉴里某张卡的数量 +1（缺文件自动按 0 创建）。"""
    path = ITEMS_DIR / f"ca_{STR_OBJ[card_name].en_name}.txt"
    write_int(path, read_int(path) + 1)


# ────────────────────────────── 卡牌模型 ──────────────────────────────
class Cards:
    def __init__(self, name, en_name, ch_name, text, rarity):
        self.name = name
        self.en_name = en_name
        self.ch_name = ch_name
        self.text = text
        self.rarity = rarity

    def __eq__(self, other):
        return isinstance(other, Cards) and self.name == other.name

    def __hash__(self):
        return hash(self.name)

    def view(self) -> None:
        input(
            f"┌─────────\n"
            f"│{self.ch_name}\n"
            f"│{self.en_name}\n"
            f"│{self.text}\n"
            f"│{self.rarity}\n"
            f"└─────────"
        )


class Substances(Cards):
    def __init__(self, *args):
        super().__init__(*args)
        self.type = "物质卡"


class Gas(Substances):
    def __init__(self, *args):
        super().__init__(*args)
        self.subtype = "气体"


class Spells(Cards):
    def __init__(self, *args):
        super().__init__(*args)
        self.type = "魔法卡"


class Packs:
    def __init__(self, name, no_, cont, pro_cont):
        self.name = name
        self.no_ = no_
        self.cont = cont
        self.pro_cont = pro_cont


# ────────────────────────────── 卡牌定义 ──────────────────────────────
H2 = Gas("H2", "H2", "氢气", "还原性强。\n│#爆炸时，HP-3！", "N")
O2 = Gas("O2", "O2", "氧气", "氧化性强。\n│#效果：HP+1。\n│#空气里也可以燃烧物质。", "R")
H2O = Substances("H2O", "H2O", "水", "生命之源。\n│#效果：洗回废料缸一张物质。", "N")
C = Substances("C", "C", "碳", "还原性强。\n│#效果：对象玩家抽1张牌。", "N")
CO2 = Gas("CO2", "CO2", "二氧化碳", "本身无毒，但浓度过高会使窒息。\n│#效果：HP-1。", "R")
CO = Gas("CO", "CO", "一氧化碳",
         "既有氧化性又有还原性，有毒。\n│#效果：有75%概率HP-1，并有75%概率再来一次。\n│#爆炸时，HP-3！", "UR")
Bunsen_Burner_ = Spells(
    "酒精灯_", "Bunsen_Burner_", "酒精灯_",
    "你知道吗？在外国化学课上多用本生灯。所以这卡中文名和英文名不一样。", "R")
Ventilate_ = Spells(
    "开窗通风_", "Ventilate_", "开窗通风_",
    "许多实验需在通风环境下进行……什么？你没闻过HCl的味道？\n│#连锁气体发动，使其无效。", "SR")
Negate_ = Spells(
    "无懈可击_", "Negate_", "无懈可击_",
    "三国杀你打过吧……其实这张牌还有个名字叫神之宣告。\n│#连锁魔法卡发动，使其无效。", "UR")

_RDS = Packs(
    "_RDS_起源之地", "_RDS",
    [H2, H2, O2, H2O, H2O, C, C, CO2, Bunsen_Burner_],
    [Ventilate_, Ventilate_, CO, Negate_],
)

STR_OBJ = {c.name: c for c in [
    H2, O2, H2O, C, CO2, CO, Bunsen_Burner_, Ventilate_, Negate_,
]}

PACK_DIC = {
    "rds": [c.name for c in _RDS.cont],
    "rds+": [c.name for c in _RDS.pro_cont],
}


# ────────────────────────────── 对战逻辑 ──────────────────────────────
class Game:
    def __init__(self):
        self.stack = []
        self.stack_ii = []
        self.to_gy = []
        self.gy = []
        self.ai_mode = True
        self.hp = [None, INITIAL_HP, INITIAL_HP]
        self.hand_card = [None, [], []]
        self.whose_turn = 0
        self.deck = list(DECK_LIST)
        random.shuffle(self.deck)
        self.reaction_lists = [
            [["H2", "酒精灯_"],
             "【反应】氢气在空气中燃烧生成水。\n(2)H2+O2==点燃==(2)H2O",
             self.h2_explosion, ["H2O"]],
            [["H2", "O2", "酒精灯_"],
             "【反应】氢气在氧气中燃烧生成水。\n(2)H2+O2==点燃==(2)H2O",
             self.h2_explosion, ["H2O"]],
            [["C", "酒精灯_"],
             "【反应】碳在空气中充分燃烧生成CO2。\nC+O2==点燃==CO2",
             None, ["CO2"]],
            [["C", "O2", "酒精灯_"],
             "【反应】碳在氧气中充分燃烧生成CO2。\nC+O2==点燃==CO2",
             None, ["CO2"]],
            [["C", "C", "酒精灯_"],
             "【反应】碳在空气中不充分燃烧生成CO。\n(2)C+O2==点燃==(2)CO",
             None, ["CO"]],
            [["C", "C", "O2", "酒精灯_"],
             "【反应】碳在氧气中不充分燃烧生成CO。\n(2)C+O2==点燃==(2)CO",
             None, ["CO"]],
            [["CO", "酒精灯_"],
             "【反应】一氧化碳在空气中燃烧。\n(2)CO+O2==点燃==(2)CO2",
             self.co_explosion, ["CO2"]],
            [["CO", "O2", "酒精灯_"],
             "【反应】一氧化碳在氧气中燃烧。\n(2)CO+O2==点燃==(2)CO2",
             self.co_explosion, ["CO2"]],
            [["C", "CO2", "酒精灯_", "酒精灯_"],
             "【反应】二氧化碳在高温下被碳还原成一氧化碳。\nC+CO2==点燃==(2)CO",
             None, ["CO", "CO"]],
        ]

    def run(self):
        self.print_rules()
        input("欢迎来到化学杀：7t-kill！！！")
        input("    玩家1 vs 玩家2（自己写的人机）")
        input("    双方开局抽3张牌")
        for _ in range(INITIAL_DRAW):
            self.draw(1)
        for _ in range(INITIAL_DRAW):
            self.draw(2)
        input("======DUEL======")
        while True:
            self.whose_turn = 1
            self.play_turn(1)
            self.whose_turn = 2
            self.play_turn(2)

    @staticmethod
    def print_rules():
        input("《规则》")
        input("    你和AI打牌，每人5滴血，轮流抽牌、出牌。")
        input("    出牌都要指定对象。")
        input("    指定玩家为对象时，写“p1”（你）或“p2”（对手）。")
        input("    在你行动时，可以输入“v”查阅一张牌。")
        input("    你可以应对一张牌来行动，称为“连锁”。")
        input("《连锁》")
        input("    “连锁”作名词表示牌桌上的一个“栈”，用于处理反制卡和化学反应，")
        input("    “（跟）连锁”作动词表示跟在牌后面出另一张牌，即把手牌打进“栈”中。")
        input("    在连锁中，你只能指定“栈”里已有的牌作为对象。")
        input("    在指定一张牌作为对象时，写一个数字表示以连锁中的第几张卡为对象。")
        input("    双方轮流选择跟连锁，直到双方都不跟时，“堆栈”结束，进入“连锁处理。”")
        input("    c[几]表示连锁中的第几张牌，")
        input("    连锁的结构为：\n[\n连锁x：[<牌名>, <指定的对象>]\n连锁x：[<牌名>, <指定的对象>]\n连锁x：[<牌名>, <指定的对象>]\n]")
        input("    连锁处理从下往上，遵循“栈”的机制。")
        input("《化学反应》")
        input("    用第2反应物或反应条件连锁第1个反应物即可。")
        input("    当化学反应需要很多牌时，请在最后一张牌时指定多个对象。可用空格隔开多个对象。")
        input("    生成物会放入新的栈中。")
        input("    *“酒精灯_”在这个游戏里是“点燃、加热、高温（需2个酒精灯）”任意一个反应条件。")
        input("    *游戏里默认有空气，大部分燃烧反应可以不用打出O2。")
        input("    好了。规则结束了。\n")

    def draw(self, player):
        if not self.deck:
            self.deck = list(self.gy)
            self.gy = []
            random.shuffle(self.deck)
        drawn = self.deck.pop(0)
        self.hand_card[player].append(drawn)
        if player == 1:
            input(f"玩家{player}抽到了{drawn}。")
        else:
            input("玩家2抽了1张牌。")

    def hurt(self, source, target, amount):
        self.hp[target] -= amount
        input(f"{source}使玩家{target}扣了{amount}滴血。")
        if self.hp[target] <= 0:
            input(f"玩家{target}死亡。")
            input("结束啦！！感谢你的游玩，找我追更哦``(^o^)/")
            raise SystemExit
        input(f"    玩家{target}还有{self.hp[target]}滴血。")

    def heal(self, source, target, amount):
        self.hp[target] += amount
        input(f"{source}使玩家{target}回了{amount}滴血。")
        input(f"    玩家{target}还有{self.hp[target]}滴血。")

    def h2_explosion(self, target):
        if random.random() <= H2_EXPLODE_CHANCE:
            self.hurt("氢气爆炸", target[1], 3)
        else:
            self.hurt('氢气"没有"爆炸', target[1], 0)

    def co_explosion(self, target):
        if random.random() <= CO_EXPLODE_CHANCE:
            self.hurt("一氧化碳爆炸", target[1], 3)
        else:
            self.hurt('一氧化碳"没有"爆炸', target[1], 0)

    def play_turn(self, player):
        input(f"====玩家{player}的回合====")
        self.draw(player)
        self.draw(player)
        while self.ask(player):
            pass
        while len(self.hand_card[player]) > MAX_HAND:
            if player == 1:
                ans = ""
                while ans not in self.hand_card[player]:
                    ans = input(
                        f"    回合结束：你的手牌超过3张，需弃牌。\n"
                        f"    手牌：{self.hand_card[player]}\n    >>> "
                    )
            else:
                ans = self.hand_card[2][0]
            self.hand_card[player].remove(ans)
            self.gy.append(ans)
        print(f"血量：{self.hp}")

    def ask(self, player):
        while True:
            if self.ai_mode and player == 2:
                return self.ai_action()

            if self.stack:
                input(f"    你的手牌：{self.hand_card[1]}")
                ans = input(f"    你要连锁{self.stack[-1][0].name}发动什么？>>> ")
            else:
                input(f"    你的手牌：{self.hand_card[1]}")
                ans = input("    你的回合。你要发动什么？>>> ")

            if ans in self.hand_card[player]:
                target = None
                while not target:
                    target = self.parse_target(input("    指定对象发动。>>> "))
                self.activate(STR_OBJ[ans], player, target)
                return True
            if ans == "v":
                name = ""
                while name not in STR_OBJ:
                    name = input("    查看什么？>>> ")
                STR_OBJ[name].view()
                continue
            if not ans:
                break
            input("    你手上没这张牌。")
        print(f"    玩家{player}不响应。")
        return False

    def parse_target(self, target):
        if target:
            try:
                idx = int(target)
                if 0 < idx <= len(self.stack):
                    return [idx]
            except ValueError:
                pass

            if target in ("p1", "p2"):
                if not self.stack:
                    return [0, int(target[-1])]
                input("    你只能应对某张牌发动，不能在连锁中攻击玩家！")

            try:
                if "0" not in target:
                    nums = sorted(int(num) for num in target.split())
                    return nums
            except ValueError:
                pass
        input("    对象指定有问题。")
        return None

    def activate(self, card, player, target):
        if self.stack:
            self.stack.append([card, target])
            self.hand_card[player].remove(card.name)
            input(f"玩家{player}连锁c{target}发动了{card.name}。")
        else:
            self.stack.append([card, target])
            self.hand_card[player].remove(card.name)
            input(f"玩家{player}以玩家{target[1]}为对象发动了{card.name}。")
            self.stack_chain(player)

    def stack_chain(self, starter):
        current = 2 if starter == 1 else 1
        input(f"        连锁1：{[self.stack[0][0].name, self.stack[0][1]]}")
        while True:
            if not self.ask(current):
                current = 2 if current == 1 else 1
                if not self.ask(current):
                    break
            for idx, item in enumerate(copy.deepcopy(self.stack), 1):
                print(f"        连锁{idx}：{[item[0].name, item[1]]}")
            current = 2 if current == 1 else 1
        self.stack_resolve()

    def stack_resolve(self):
        while self.stack:
            card, target = self.stack[-1]
            self.resolve_card(card, target)
        input("==连锁处理结束==")
        self.gy.extend(self.to_gy)
        self.to_gy = []
        if self.stack_ii:
            self.stack = copy.deepcopy(self.stack_ii)
            self.stack_ii = []
            self.stack_chain(self.whose_turn)

    def resolve_card(self, card, target):
        getattr(self, f"resolve_{card.en_name}")(target)

    def _finish(self):
        self.to_gy.append(self.stack.pop()[0].name)

    def resolve_H2(self, target):
        if target[0]:
            self.react(target)
        self._finish()

    def resolve_O2(self, target):
        if not target[0]:
            self.heal("O2", target[1], 1)
        else:
            self.react(target)
        self._finish()

    def resolve_H2O(self, target):
        if not target[0]:
            if target[1] == 1:
                ans = ""
                while ans not in self.gy and self.gy:
                    ans = input(f"    废料缸:{self.gy}\n    【？】选一张洗回>>> ")
                if ans in self.gy:
                    self.gy.remove(ans)
                    self.deck.insert(0, ans)
            elif target[1] == 2 and self.gy:
                self.deck.insert(0, self.gy.pop(-1))
        else:
            self.react(target)
        self._finish()

    def resolve_C(self, target):
        if not target[0]:
            self.draw(target[1])
        else:
            self.react(target)
        self._finish()

    def resolve_CO2(self, target):
        if not target[0]:
            self.hurt("CO2", target[1], 1)
        else:
            self.react(target)
        self._finish()

    def resolve_CO(self, target):
        if not target[0]:
            while random.random() <= CO_POISON_CHANCE:
                self.hurt("CO的毒", target[1], 1)
            input("    毒性结束。")
        else:
            self.react(target)
        self._finish()

    def resolve_Bunsen_Burner_(self, target):
        if not target[0]:
            input("    拿酒精灯烧人？牛逼吗。")
            self.hurt("酒精灯", target[1], 0)
        else:
            self.react(target)
        self._finish()

    def resolve_Ventilate_(self, target):
        if target[0] and isinstance(self.stack[-2][0], Gas):
            input(f"开窗通风_使{self.stack[-2][0].name}无效了。")
            self.gy.append(self.stack.pop(-2)[0].name)
        else:
            input("    开窗通风打空了。")
        self._finish()

    def resolve_Negate_(self, target):
        if target[0] and self.stack[-2][0].type == "魔法卡":
            input(f"无懈可击_使{self.stack[-2][0].name}无效了。")
            self.gy.append(self.stack.pop(-2)[0].name)
        else:
            input("    无懈可击打空了。")
        self._finish()

    def react(self, target):
        t_input = sorted(
            [self.stack[i - 1][0].name for i in target]
            + [self.stack[-1][0].name]
        )
        for c_input, description, effect, c_output in self.reaction_lists:
            if t_input != c_input:
                continue
            input(description)
            if effect:
                effect(self.stack[0][1])
            base_target = self.stack[target[0] - 1][1]
            for name in c_output:
                self.stack_ii.insert(0, [STR_OBJ[name], base_target])
            for idx in sorted(target, reverse=True):
                self.to_gy.append(self.stack.pop(idx - 1)[0].name)
            return True
        input("（没有反应）")
        return False

    def ai_action(self):
        hand = self.hand_card[2]
        if self.stack:
            top = self.stack[-1]
            c1_target = self.stack[0][1]
            if top[0] == H2 and c1_target[1] == 1 and "酒精灯_" in hand:
                self.activate(Bunsen_Burner_, 2, [len(self.stack)])
                return True
            if top[0] == Bunsen_Burner_ and c1_target[1] == 1 and "H2" in hand:
                self.activate(H2, 2, [len(self.stack)])
                return True
            if top[0] == C and top[1] == [0, 1] and "酒精灯_" in hand:
                self.activate(Bunsen_Burner_, 2, [len(self.stack)])
                return True
            if top[0] == CO and top[1] == [0, 2] and "酒精灯_" in hand:
                self.activate(Bunsen_Burner_, 2, [len(self.stack)])
                return True
            if (isinstance(top[0], Gas) and c1_target[1] == 2
                    and top[0].name != "O2" and "开窗通风_" in hand):
                self.activate(Ventilate_, 2, [len(self.stack)])
                return True
            if (isinstance(top[0], Spells) and len(self.stack) % 2 == 1
                    and "无懈可击_" in hand):
                self.activate(Negate_, 2, [len(self.stack)])
                return True
        else:
            for name, target in [
                ("H2", [0, 1]), ("O2", [0, 2]), ("H2O", [0, 2]),
                ("C", [0, 2]), ("CO2", [0, 1]), ("CO", [0, 1]),
            ]:
                if name in hand:
                    if name == "H2" and "酒精灯_" not in hand:
                        continue
                    self.activate(STR_OBJ[name], 2, target)
                    return True
        input("    玩家2不行动。")
        return False


# ────────────────────────────── 主页 / 玩家页 / 构筑页 ──────────────────────────────
def pg_main():
    while True:
        ans = input(
            "====主页================\n"
            "1.玩家\n"
            "2.构筑\n"
            "3.对战\n"
            "4.退出游戏\n"
            ">>> "
        )
        if ans == "1":
            pg_player()
        elif ans == "2":
            pg_building()
        elif ans == "3":
            Game().run()
        elif ans == "4":
            return
        else:
            input("请输入正确数字。")


def pg_player():
    while True:
        ans = input(
            "====玩家页================\n"
            "1.图鉴\n"
            "2.卡包\n"
            "3.返回主页\n"
            ">>> "
        )
        if ans == "1":
            for card in STR_OBJ.values():
                path = ITEMS_DIR / f"ca_{card.en_name}.txt"
                print(f"{read_int(path)}x")   # 文件不存在会自动建 0
                card.view()
        elif ans == "2":
            pack_path = ITEMS_DIR / "pack_1_rds_命运之开端.txt"
            pack_count = read_int(pack_path)  # 缺文件自动建 0
            input(f"1. rds·命运之开端 {pack_count}x")
            while True:
                ans = input("你要开什么卡包？（写数字，回车跳过）\n>>> ")
                if ans != "1":
                    input("由于没有输入数字，即将返回玩家页。")
                    break
                try:
                    count = int(input("rds·命运之开端，多少包？>>> "))
                except ValueError:
                    input("由于没有输入数字，即将返回玩家页。")
                    break
                if count == 0:
                    input("sb。")
                elif 0 < count <= pack_count:
                    pack_count -= count
                    write_int(pack_path, pack_count)
                    input(f"已拆开{count}包“rds·命运之开端”！")
                    for _ in range(count):
                        for _ in range(4):
                            name = random.choice(PACK_DIC["rds"])
                            add_to_collection(name)
                            input(f"{STR_OBJ[name].rarity} {name}！")
                        name = random.choice(PACK_DIC["rds+"])
                        add_to_collection(name)
                        input(f"{STR_OBJ[name].rarity} {name}！")
                else:
                    input(f"你的“rds·命运之开端”只有{pack_count}包！")
        elif ans == "3":
            return
        else:
            input("请输入正确数字。")


def pg_building():
    new_build_path = USERDATA / "new_build.txt"
    new_build = read_text(new_build_path, "")  # 缺文件自动建空文件
    if not new_build:
        input("看来你是第一次构筑，下面是构筑规则。")
        input("N6张，R6张，SR5张，UR3张，合计20张整。可以下位替代。")
        input("同名卡最多3张。")
        input("编辑时每次只能输入一张卡牌。")
        write_text(new_build_path, "True")
    while True:
        ans = input(
            "====构筑你的牌组吧！========\n"
            "1.构筑1\n"
            "2.构筑2\n"
            "3.构筑3\n"
            "4.返回主页>>> "
        )
        if ans in ("1", "2", "3"):
            input(f"==构筑{ans}==")
            # 缺的 caN.txt 会用 DEFAULT_DECK 自动补齐
            ca_list = [read_build_card(ans, i) for i in range(1, BUILD_SIZE + 1)]
            for i, ca in enumerate(ca_list, 1):
                input(f"{i}. {STR_OBJ[ca].rarity} {ca}")
        elif ans == "4":
            return
        else:
            input("请输入正确数字。")


def main():
    pg_main()


if __name__ == "__main__":
    main()
