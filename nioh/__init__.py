"""本机仁王 3 知识助手。"""

import os

for key in ("LANGCHAIN_TRACING", "LANGCHAIN_TRACING_V2", "LANGSMITH_TRACING"):
    os.environ[key] = "false"
