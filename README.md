# CT 伪影图像问答与知识文本

**[下载两类数据和原图（ZIP，约 3.7 MB）](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_VQA_text.zip)**　·　[只看两页 Excel](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/bank/CT.xlsx)

完整解压后打开 `CT/CT.xlsx`。第一页看图答题，第二页查伪影知识。Excel 用中文展示，两个 JSONL 文件都保留中英文，每行对应一条记录。

## 1. 论文原图 VQA

[**vqa.jsonl**](bank/vqa.jsonl) 收录 **10 篇论文、19 幅整图、31 道问答**。选取可以直接从图中判断的形态、部位、可见性和面板差异。保留原图的拼图布局、箭头和字母。包内没有论文统计表、折线图或柱状图。

每题只读一幅 `image` 和一条 `question`，以 `answer` 为参考答案。图片路径相对 JSONL 所在目录。英文用 `question_en` 和 `answer_en`。追溯论文、图号和面板时查 `source`，这些信息不送入模型。

其中 **4 幅**含模拟失真或模拟环纹，已在 Excel 和 `source.origin` 标明。多题可共用一幅图，题数不能当作病例数。划分数据时按 `source.paper_id` 分组，并检查跨论文重复图像。

## 2. 伪影知识文本

[**text.jsonl**](bank/text.jsonl) 收录 **23 个主题、92 段双语文本**，参考 35 项文献资料。去掉标题后，中文正文共 9,206 个字符，英文正文共 4,626 词。Excel 第二页按主题横向排列，每段下方的蓝字可打开主要参考资料。

| 每个主题的四段文字 | `kind` | 以肩部光子不足样条纹为例 |
|---|---|---|
| 怎样形成 | `mechanism` | 某些角度透射光子过少，衰减估计不稳定，误差在重建时沿对应方向延伸。 |
| 什么情况下容易出现 | `conditions` | 射线横穿双肩时经过的肌肉和骨骼很厚，侧向信号可能特别弱。 |
| 在哪里看得更清楚 | `visibility` | 在颈胸交界的轴位软组织窗看横向粗糙条纹，再与上方颈部比较。 |
| 对照举例 | `example` | 比较颗粒状条纹和宽而平滑的暗带，说明单看图像还不能确定光子计数。 |

示例依据 [Barrett 与 Keat 的综述](https://pubmed.ncbi.nlm.nih.gov/15537976/) 和 [CT 成像教材第 8 章](https://www.ncbi.nlm.nih.gov/books/NBK546157/)。对照情境和数字演算标为 `teaching_example: true`，不计作真实病例。

每行用 `text` 或 `text_en` 直接读取标题及正文，来源和定位线索见 `sources` 与 `source_note`。旧版以主题为一行，新版用 `topic_id` 保留原主题编号，`id` 区分每一段。训练时把同主题的四段和对应译文放在同一数据分组中。

两类内容均为依据论文整理的研究草稿，尚待专业复核（`reviewed: false`）。用于伪影分类前，需另行核对类别和严重程度标签。

[历史台账、实验计划与完整溯源资料](ARCHIVE.md)　·　[图像署名](bank/ATTRIBUTION.md)　·　运行 `python pipeline/two_sets.py` 可离线校验下载包。
