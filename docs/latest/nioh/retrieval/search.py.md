# `nioh/retrieval/search.py`

- **职责**　建立中英文倒排表，按来源与必含词求交，按词频权重和标题相关性排序。对装备及套装名称使用跳表优先匹配，分类消歧并应用必含词
- **调用**　Index(docs).search(question, source, required)
- **输入**　问题、来源、必含词列表
- **输出**　按页面和章节去重的前四项证据
- **权限**　只读写内存
- **验证**　scripts/dev/run.ps1 test retrieval
