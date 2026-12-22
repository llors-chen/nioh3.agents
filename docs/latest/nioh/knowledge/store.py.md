# `nioh/knowledge/store.py`

- **职责**　校验相对路径，拒绝越界与链接，使用同目录临时文件替换快照
- **调用**　checked(name)、save(data)、load()
- **输入**　项目相对路径、可序列化对象
- **输出**　已检查路径或快照字典
- **权限**　快照写入固定的 data 目录
- **验证**　scripts/dev/run.ps1 test knowledge
