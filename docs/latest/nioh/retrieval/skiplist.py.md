# `nioh/retrieval/skiplist.py`

- **职责**　以递增编号构造跳表，按最短列表发起多路跳跃求交
- **调用**　SkipList.append、seek、intersect
- **输入**　有序非负文档编号
- **输出**　满足全部条件的升序编号
- **权限**　只读写内存
- **验证**　scripts/dev/run.ps1 test retrieval
