# `nioh/retrieval/diagnostics.py`

- **职责**　记录单轮执行顺序、受限上下文、调用结果、耗时、修正次数及回退原因，屏蔽推理字段与敏感文本
- **调用**　Run.add、Run.finish 与 public_text
- **输入**　单轮调用结果、公开回答和单调时钟
- **输出**　脱敏后的步骤与分段毫秒数
- **权限**　仅内存，不采集请求头和原始响应
- **验证**　scripts/dev/run.ps1 test retrieval
