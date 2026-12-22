# `nioh/knowledge/collect.py`

- **职责**　读取固定 Wiki 页面，按标题和正文分段，统计游戏目录及文件大小。在三个资料页额外提取装备记录，结构不符时保留旧快照
- **调用**　scripts/dev/run.ps1 sync
- **输入**　MediaWiki parse API、父目录元数据
- **输出**　带版本链接和关系的 data/knowledge.json
- **权限**　联网只读 Wiki，本地只读枚举，快照经 store 写入，失败保留旧值
- **验证**　scripts/dev/run.ps1 test knowledge
