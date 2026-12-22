# `tests/web/test_screenshot.py`

- **职责**　检查本地 OCR、文本框合并、手工确认及双宽度下的配装保存与重新编辑
- **调用**　scripts/dev/run.ps1 test web
- **输入**　合成图片和模拟中文识别结果
- **输出**　OCR 与浏览器测试报告
- **权限**　本机 CPU 与临时回环端口，不使用个人图像
- **验证**　4 项用例通过
