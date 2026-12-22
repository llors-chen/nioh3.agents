# 装备导入与识别

## 当前支持

在“配装”页选择一件装备或“未指定名称”，选择截图、拖放、粘贴或逐行录入。相同装备在主副位置拥有独立的词条及实际数值。截图与文字识别仅限本机，原图与未采纳的识别原文不写入数据库。配装保存于浏览器本地存储。请勿在图片中包含密钥、聊天或账号信息。

| 环节 | 技术选择 | 作用 |
| --- | --- | --- |
| 图片读取 | [Pillow](https://pillow.readthedocs.io/en/stable/reference/Image.html) | 按实际文件格式解码，检查像素数、方向、动画和尺寸 |
| 文字识别 | [RapidOCR](https://github.com/RapidAI/RapidOCR) 与 [ONNX Runtime 发行包](https://pypi.org/project/rapidocr-onnxruntime/) | 在本机 CPU 上识别中文、字母、符号和数字，得到文字框和置信度 |
| 文本标准化 | [OpenCC Python](https://pypi.org/project/opencc-python-reimplemented/) | 简繁转换，另用 Unicode 规范化处理全角符号 |
| 词条匹配 | [RapidFuzz](https://github.com/rapidfuzz/RapidFuzz) | 根据名称接近程度和数值区间排序，在指定部位内最多返回五个候选 |
| 评估备选 | [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) | 若后续实图出现小字和复杂背景错误，可用于与当前引擎对照评测，当前未安装此框架 |

## 数值与确认

同一行的数字或评级可能被单独识别。系统按文本框高度和位置与左侧名称合并。匹配先校验装备类型，保留固有、星号和地狱武器等目录标记，对名称与实测数值分别打分。相似度仅用于排序。数值相近、名称不同的记录仍需逐行核对，特别留意小数点、百分号和负号。即使置信度很高也不会自动应用。

一张合成中文面板经浏览器和本机接口完成验证，包含名称、两条百分比与一条整数。一条名称多识别出字母，候选仍匹配到预期词条。此样例不代表真实游戏准确率。建议裁剪当前装备面板，避免比较面板与背包列表并排造成误合并。OCR 最多返回 60 行，每行最多 128 字。

## 存档是否可用

公开工具表明部分 PC 版本能读取装备记录及其词条。[Nioh3EquipmentAffixEditor 中文说明](https://github.com/lylarcher/Nioh3EquipmentAffixEditor/blob/main/README.zh-CN.md)介绍了武器、防具、饰品等记录，区分词条槽和套装信息，并说明不同存档版本布局有差异。[另一份社区项目的词条表](https://github.com/alfizari/Nioh-3-Save-Editor/blob/main/effects.json)也可用于核对名称和装备类别。

目前无法确认这些资料可以稳定地把用户存档中的每件装备映射到当前武士和忍者的十个穿戴位置。物品目录编号不能区分两把同名武器的实际词条。还需版本、装备实例标识、所属风格、穿戴位置、词条标识及显示值等信息。若只有背包记录，应由用户选择目标位置，不自动当作穿戴中。

本版没有读取、解密或修改原始存档，也未运行第三方编辑器。后续可优先验证由用户提供的、已去除账号和路径的结构化导出样本，逐件与游戏面板对照，版本不匹配或数值含义不明时保留为候选。
