# 数据来源与使用范围

## 装备与词条

- [仁王中文 Wiki](https://www.niohwiki.com/mediawiki/) 的防具、武器、守护灵等页面提供固有词条、套装效果、件数门槛及数值。每个片段保留原页修订链接。
- 静态资料源为神烦～（3DM，哔哩哔哩署名 -神-烦-）整理的《仁王3词条装备库 v2.21》，使用 [lylarcher 维护的 JSON 数据](https://github.com/lylarcher/Nioh3EquipmentAffixEditor/tree/2409a4fdb9fbf948f65d3958ec94c2b31d5b5404/data)。参见[原始资料署名和使用说明](https://github.com/lylarcher/Nioh3EquipmentAffixEditor/blob/2409a4fdb9fbf948f65d3958ec94c2b31d5b5404/third_party/source-data/README.md)。限个人非商业学习使用，保留署名。仓库和交付包不分发源表、快照、存档或游戏文件。
- 同步仅下载装备、饰品、近战词条、远程词条、防具词条和饰品词条六张固定版本 JSON 表。装备按物品编号区分，跨表匹配使用风格、分类和名称。部件按头、身、手、膝、足的原表顺序拆分。缺位符和无法对应的数据不当作零。词条保留适用标签和原表显示值，不将内部编码的数值当作游戏百分比。
- 十个槽位和副武器规则采用本项目用户指定的配装方式。套装按实际装备件数计算，不限于固定六件或七件。[八尺琼勾玉资料](https://gamewith.jp/nioh3/544156)说明需求件数减一。同名减免不叠加。手动指定恩宠只用于试算，不证明游戏内能刷出该组合。

## 单件固定属性

[Wiki 武器表](https://www.niohwiki.com/mediawiki/index.php?oldid=2445)和[防具表](https://www.niohwiki.com/mediawiki/index.php?oldid=2593)保留原修订。按武器类别和确定别名匹配，防具按五个部位分别读取。补充数据按人工核对的名称、风格与 v2.21 效果编号连接，运行时无需访问 GameWith。

- [GameWith 饰品表](https://gamewith.jp/nioh3/540728)用于核对两种风格的手镜、念珠、笛子及其他饰品。棕色与黄色对应不明、矢立数值冲突等情况保留未知。
- [GameWith 防具表](https://gamewith.jp/nioh3/540722)补充特殊头盔。炎狱和冰狱防具按头、身、臂、腿、足拆分。腿甲依据部位词条表和炎狱腿甲资料，采用地狱近距离攻击精力伤害 +1.5%。足部不同资料数值有出入，默认沿用中文 Wiki 参考值，以实物校正为准。
- 1,021 件中有 603 件绑定 604 条固定效果，6 件明确无固定词条。其余 412 件中有 263 件可查套装，不将其套装效果视作单件属性。尚未确认的条目不推断数值。

## 资料核对线索

[Nexus 文件列表](https://www.nexusmods.com/nioh3/mods/6?tab=files)列有 CE 表及物品 ID 数据，版本与本项目静态词条表不同。[RDBExplorer 仓库](https://github.com/MrIkso/RDBExplorer)说明存在仁王 3 资源归档浏览工具。二者均未运行，未从游戏进程、存档或游戏归档提取信息。没有把这些工具条目视为当前版本的完整解包资料。
