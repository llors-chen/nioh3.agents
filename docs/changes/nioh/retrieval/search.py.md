# `nioh/retrieval/search.py` 变更记录

## 版本 0.7.0 · 2026-12-22

新增 `Index.effects`：对目标短语做跳表求交并保留全部命中，按章节、编号与正文排序，供配装证据核对而不经过前四名相关性截断。

验证方式为 `scripts/dev/run.ps1 test retrieval`。

## 版本 0.3.0 · 2026-12-22

通过跳表定位单件、套装和词条，按风格与部位排序。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.2.0 · 2026-12-22

对装备及套装名称使用跳表优先匹配，分类消歧并应用必含词。

验证方式为 scripts/dev/run.ps1 test retrieval。

## 版本 0.1.0 · 2026-12-22

首次纳入项目。建立中英文倒排表，按来源与必含词求交，按词频权重和标题相关性排序。

验证方式为 scripts/dev/run.ps1 test retrieval。
