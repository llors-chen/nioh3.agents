# `nioh/retrieval/builds.py`

- **职责**　识别十二类配装目标，按风格、槽位、固定百分比与套装门槛比较候选，用十槽配装器独立复核结果
- **调用**　objective 与 recommend，由 Assistant.retrieve 调用
- **输入**　问题、十槽目录和套装记录
- **输出**　推荐表、出处、已校验属性和件数，或空结果
- **权限**　只读内存，不写用户配装
- **验证**　scripts/dev/run.ps1 test retrieval
