# `nioh/retrieval/search.py`

- **职责**　通过跳表定位单件、套装和词条，按风格与部位排序；另提供 effects 对目标短语全量求交，保留全部命中供配装证据核对，不做前四名截断
- **调用**　Index(docs).search(question, source, required)；Index(docs).effects(phrases, source, required)
- **输入**　问题或目标短语、来源、必含词列表
- **输出**　search 返回按页面和章节去重的前四项证据；effects 返回按章节、编号与正文排序的全部命中文档
- **权限**　只读写内存
- **验证**　scripts/dev/run.ps1 test retrieval
