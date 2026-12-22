# `nioh/knowledge/equipment.py`

- **职责**　规范套装名，去除用于说明人物的尾注以关联武器和防具
- **调用**　equipment(soup, title, url)
- **输入**　已清理的 Wiki HTML、标题、修订链接
- **输出**　带 item、group、attrs 及关系边的分类记录
- **权限**　只处理内存数据
- **验证**　scripts/dev/run.ps1 test knowledge
