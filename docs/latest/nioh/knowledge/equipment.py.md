# `nioh/knowledge/equipment.py`

- **职责**　解析武器、防具、恩宠和守护灵表格，关联套装各件数效果及属性
- **调用**　equipment(soup, title, url)
- **输入**　已清理的 Wiki HTML、标题、修订链接
- **输出**　带 item、group、attrs 及关系边的分类记录
- **权限**　只处理内存数据
- **验证**　scripts/dev/run.ps1 test knowledge
