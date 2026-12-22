# `nioh/retrieval/search.py`

- **职责**　通过跳表定位单件、套装和词条，按风格与部位排序
- **调用**　Index(docs).search(question, source, required)
- **输入**　问题、来源、必含词列表
- **输出**　按页面和章节去重的前四项证据
- **权限**　只读写内存
- **验证**　scripts/dev/run.ps1 test retrieval
