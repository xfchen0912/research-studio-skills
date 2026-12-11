# Research Studio Skills

一套用于科研论文和期刊插图的个人工作流。两项技能可分别使用，通过项目清单约定图号、面板顺序和正文引用。

| 入口 | 适用任务 |
| --- | --- |
| [manuscript-studio](skills/manuscript-studio/SKILL.md) | 对照模板审稿、原位修订 Word、保护 Zotero 域、检查公式和补充材料 |
| [figure-studio](skills/figure-studio/SKILL.md) | 规划毫米布局、选择出版样式、检查空间图和导出文件 |

## 从哪里开始

1. 查看 [PLAN.md](PLAN.md) 的里程碑、验收条件和第一批任务。
2. 在独立的论文项目里参考 [project.yaml](examples/demo/project.yaml) 建立清单。示例只含模拟元数据。
3. 按 [英文说明](README.md#check-the-scaffold) 运行自测和清单检查。

初版提供文字工作流、两套绘图配置和图号清单校验。Word 生成、Zotero 自动修复、自动组图和导出文件审查将在后续里程碑分别验收。

## 调用示例

- `$manuscript-studio 对照我的参考稿，先列出图表引用、行内公式和补表对应关系的问题。`
- `$figure-studio 用 nm-pub-v1 规划一张 180 mm 宽的整图，给出各 panel 的毫米坐标和共享图例位置。`
- `$figure-studio 和 $manuscript-studio 核对整图、图注与 Results 的 panel 对应关系，列出缺失和错引。`

## Word 与 Markdown 检查

现可通过 `research_studio.manuscript.docx_audit` 只读检查 Word 的 Zotero 域、待确认占位与上标，并使用 Pandoc 比较按顺序提供的 Markdown 章节。详见英文 README 的命令和检查边界。实际 Zotero Refresh 与逐页排版检查仍需桌面环境。
