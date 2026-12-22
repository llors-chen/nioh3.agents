# `scripts/ci/package.py`

- **职责**　按目录和扩展名选择源码、测试、配置与文档形成交付包。模型目录仅打包公开模板，排除本机密钥和私有配置
- **调用**　scripts/dev/run.ps1 package
- **输入**　项目源码及文档白名单
- **输出**　dist/nioh3-agents.zip
- **权限**　只写项目 dist，排除运行快照和环境
- **验证**　打开 ZIP 核对文件清单与完整性
