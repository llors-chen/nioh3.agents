# `nioh/knowledge/innate.py`

- **职责**　核对装备名称别名、武士与忍者饰品编号、特殊头盔及防具分部位效果
- **调用**　wiki_name、accessory、armor_effect，由 build_catalog 调用
- **输入**　风格、名称、部位索引与本机目录
- **输出**　参考效果、别名或空值
- **权限**　只在内存中查表
- **验证**　scripts/dev/run.ps1 test knowledge
