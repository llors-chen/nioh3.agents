"""Synthetic MCP fixtures: wiki, equipment, set, grace and affix records (no real snapshot)."""

from nioh.mcp.service import KnowledgeService
from nioh.models.deepseek import DeepSeek

WIKI_URL = "https://www.niohwiki.com/mediawiki/index.php?oldid=1"


def sample_docs():
    return [
        {
            "source": "wiki",
            "title": "仁王3",
            "section": "琢技",
            "body": "琢技测试充能。",
            "url": WIKI_URL,
            "edges": [["仁王3", "包含章节", "琢技"]],
        },
        {
            "source": "wiki",
            "title": "问答",
            "section": "三代九十九武器",
            "body": "答：本问答提及九十九化身、九十九武器。",
            "url": WIKI_URL,
            "edges": [],
        },
        {
            "source": "wiki",
            "title": "恩宠（顿悟的旅途）",
            "section": "大黑天（恩宠（顿悟的旅途））",
            "item": "大黑天",
            "group": "恩宠（顿悟的旅途）",
            "body": "大黑天 7件效果：忍术威力 +83。",
            "attrs": {"7件效果": "忍术威力 +83"},
            "url": WIKI_URL,
            "edges": [],
        },
        {
            "source": "wiki",
            "title": "资料",
            "group": "忍者轻甲",
            "item": "甲衣",
            "section": "甲衣",
            "attrs": {"套装": "甲套", "2件效果": "忍术伤害 +10.2%"},
            "body": "甲套测试件。",
            "url": WIKI_URL,
            "edges": [],
        },
        {
            "source": "catalog",
            "title": "装备",
            "section": "恶鬼手甲（武士·手甲）",
            "item": "恶鬼手甲",
            "uid": "1001",
            "style": "武士",
            "group": "手甲",
            "slots": ["手臂"],
            "body": "固定词条：刺击伤害 +4.2%。",
            "attrs": {"固有词条": "刺击伤害 +4.2%"},
            "url": "https://github.com/lylarcher/Nioh3EquipmentAffixEditor/blob/x/data.json",
            "wiki_url": "",
            "edges": [],
        },
        {
            "source": "catalog",
            "title": "装备",
            "section": "甲衣 胸甲（忍者·身体）",
            "item": "甲衣 胸甲",
            "uid": "1002",
            "style": "忍者",
            "group": "身体",
            "slots": ["身体"],
            "body": "甲套测试件。",
            "attrs": {"套装": "甲套"},
            "url": "https://github.com/lylarcher/Nioh3EquipmentAffixEditor/blob/x/data.json",
            "wiki_url": "",
            "edges": [],
        },
        {
            "source": "catalog",
            "title": "装备",
            "section": "试棍（忍者·机关棍）",
            "item": "试棍",
            "uid": "1003",
            "style": "忍者",
            "group": "机关棍",
            "slots": ["主武器"],
            "body": "固定词条：忍术伤害 +3.3%。",
            "attrs": {"固有词条": "忍术伤害 +3.3%"},
            "url": "https://github.com/lylarcher/Nioh3EquipmentAffixEditor/blob/x/data.json",
            "wiki_url": "",
            "edges": [],
        },
        {
            "source": "catalog",
            "title": "套装",
            "section": "甲套（忍者套装）",
            "item": "甲套",
            "style": "忍者",
            "members": ["甲衣 胸甲"],
            "attrs": {"2件效果": "忍术伤害 +10.2%"},
            "body": "甲套 2件效果：忍术伤害 +10.2%。",
            "url": "",
            "wiki_url": "",
            "edges": [],
        },
        {
            "source": "catalog",
            "title": "词条",
            "section": "九十九化身时造成的伤害增加 +4.9%（近战·0x1）",
            "affix": "九十九化身时造成的伤害增加 +4.9%",
            "group": "测试",
            "tags": ["近战"],
            "attrs": {"适用部位": "近战", "类型": "造成伤害", "生效规则": "仅主武器"},
            "body": "词条：九十九化身时造成的伤害增加 +4.9%。适用部位：近战。类型：造成伤害。生效规则：仅主武器",
            "url": "",
            "wiki_url": "",
            "edges": [],
        },
    ]


def make_service():
    return KnowledgeService(
        {"docs": sample_docs(), "updated": "2026-01-01T00:00:00+00:00"}, DeepSeek()
    )
