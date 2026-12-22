# `nioh/__init__.py`

- **职责**　在模块加载前关闭 LangChain 和 LangSmith 的环境追踪开关
- **调用**　import nioh
- **输入**　进程环境
- **输出**　禁用远程追踪的环境变量
- **权限**　仅修改当前 Python 进程环境
- **验证**　scripts/dev/run.ps1 test retrieval
