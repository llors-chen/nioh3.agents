# `nioh/knowledge/collect.py`

- **职责**　合并 Wiki、静态装备与词条资料、十槽规则及目录元数据
- **调用**　scripts/dev/run.ps1 sync
- **输入**　MediaWiki、固定版本静态 JSON 与父目录元数据
- **输出**　带版本链接和关系的 data/knowledge.json
- **权限**　只读公开资料和安装目录元数据，缓存与原子快照仅写入项目 data
- **验证**　scripts/dev/run.ps1 test knowledge
