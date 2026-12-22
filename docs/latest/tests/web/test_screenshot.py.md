# `tests/web/test_screenshot.py`

- **职责**　验证截图识别、重复固定词条合并、校正持久化、还原参考、旧版记录转换，以及恩宠图鉴缺件数、逐槽指定恩宠和含恩宠合计的显示
- **调用**　scripts/dev/run.ps1 test web
- **输入**　合成图片、合成恩宠目录和模拟中文识别结果
- **输出**　OCR 与浏览器测试报告
- **权限**　本机 CPU 与临时回环端口，不使用个人图像
- **验证**　scripts/dev/run.ps1 test web（8 项用例通过）
