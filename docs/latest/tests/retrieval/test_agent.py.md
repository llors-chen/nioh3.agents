# `tests/retrieval/test_agent.py`

- **职责**　验证配装目标、过滤边界、自由生成、超时与异常引用回退、截断响应、诊断隔离；并覆盖恩宠计件与联合占槽、增伤证据检索与分列、多恩宠顺序与否定说法、幻术与忍术威力目标、输入顺序稳定性及无证据不试算
- **调用**　scripts/dev/run.ps1 test retrieval
- **输入**　合成目录、合成恩宠、模拟模型和临时数据库
- **输出**　pytest 报告
- **权限**　不使用真实密钥和外网，仅在项目测试临时目录写入
- **验证**　scripts/dev/run.ps1 test retrieval
