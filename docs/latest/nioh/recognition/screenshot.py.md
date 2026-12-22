# `nioh/recognition/screenshot.py`

- **职责**　限定图片类型、尺寸与像素数，使用本地 OCR 合并名称和数值框
- **调用**　recognize(payload)
- **输入**　PNG、JPEG 或 WebP 的内存字节
- **输出**　最多 60 行原文及置信度
- **权限**　不接受文件路径或 URL，不写原图，不发送到外部模型
- **验证**　scripts/dev/run.ps1 test web
