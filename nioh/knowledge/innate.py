"""Reviewed joins between Wiki names, GameWith accessories and v2.21 effect IDs."""

import re
from unicodedata import normalize

ARMOR_URL = "https://gamewith.jp/nioh3/540722"
HELMETS = {
    ("忍者", "风神头盔"): "对无伤敌人造成的近距离伤害 +2.0%",
    ("忍者", "木灵碗"): "感应木灵",
    ("忍者", "丛云形盔"): "灵力增加量 +1.4%",
    ("武士", "千千古头盔"): "箭弹命中时召唤千千古",
}

ACCESSORY_URL = "https://gamewith.jp/nioh3/540728"

# Only join reviewed names. The brown/yellow variants and conflicting values remain open.
COMMON = {
    "护身符": 0xCB3E,
    "扇子(白)": 0x2ABA,
    "扇子(红)": 0x705D,
    "扇子(黑)": 0x3CB1,
    "纱剪": 0x642B,
    "葫芦": 0x6FD7,
    "念珠(黑)": 0xD020,
    "龙笛": 0xDED8,
    "兄弟护身符": 0x5032,
    "白椿发簪": 0x1CB5,
    "勾玉(绿)": 0x9911,
    "勾玉(红)": 0xEC87,
    "勾玉(白)": 0x5B2F,
    "印笼(黑)": 0x70FA,
    "印笼(红)": 0x6456,
    "烟管": 0xAA96,
    "发梳": 0xC023,
    "算盘": 0x2137,
    "胧月笛": 0x8B97,
    "柯亭": 0x82EE,
    "水龙": 0x39ED,
    "木灵吊饰": 0xAAC1,
    "千千古吊饰": 0xE13D,
    "除火护身符": 0xD559,
    "除水护身符": 0xFA74,
    "除雷护身符": 0xAF36,
    "除风护身符": 0xA63B,
    "除毒护身符": 0x3E32,
    "除麻痹护身符": 0x03A2,
}
BY_STYLE = {
    "武士": {
        "信玄的军扇": 0xC62B,
        "念珠(白)": 0x9EC2,
        "蝉折之笛": 0xCBE8,
        "六壬式盘": 0x6B13,
        "叶二": 0x22E6,
        "手镜": 0xF7A1,
    },
    "忍者": {"念珠(白)": 0xED48, "蝉折之笛": 0x8B53, "叶二": 0x9911, "手镜": 0xA934},
}


def accessory(name, style, labels):
    if name == "八尺琼勾玉":
        return "组合效果的所需装备数 -1"
    if name == "善擦毛球吊饰":
        return "吸收精华后赋予移动速度上升"
    code = BY_STYLE.get(style, {}).get(name, COMMON.get(name))
    return labels.get(code, "")


ALIASES = {
    "长曾祢虎彻": "长曾袮虎彻",
    "独脚踏鞴大太刀": "独脚鞜犕大太刀",
    "独脚踏鞴之锤": "独角踏鞴之锤",
    "盗贼首领大太力": "盗贼首领大太刀",
    "赤栋大槌": "赤栎大锤",
    "两面宿摊之斧": "两面宿傩之斧",
    "两面宿摊之剑": "两面宿傩之剑",
    "两面宿傩之引": "两面宿傩之弓",
    "稿编笠形盔": "稿编笠头盔",
}


def wiki_name(name):
    name = normalize("NFKC", name)
    if re.fullmatch(r"善擦帽子\([^)]+\)", name):
        return "善擦帽子"
    return ALIASES.get(name, name).replace("大槌", "大锤")


def armor_effect(raw, index):
    parts = re.split(r"\s*[;；]\s*", raw)
    if len(parts) == 5:
        # Wiki repeats attack damage on the legs. v2.21 and GameWith specify Ki damage.
        value = parts[index]
        if index == 3 and value == "近距离攻击伤害（地狱） +1.5%":
            return "近距离攻击精力伤害（地狱） +1.5%"
        return value
    if raw in ("不易被敌人发现 D+", "打倒敌人时赋予▲自动恢复体力"):
        return raw
    return ""
