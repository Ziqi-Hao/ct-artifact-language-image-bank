# CT 伪影图像问答与知识文本

**[下载两类数据和原图（ZIP，约 3.7 MB）](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_VQA_text.zip)**　·　[只看两页 Excel](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/bank/CT.xlsx)

完整解压后打开 `CT/CT.xlsx`。第一页看图答题，第二页查伪影知识。Excel 用中文展示，两个 JSONL 文件都保留中英文，每行对应一条记录。

## 1. 论文原图 VQA

[**vqa.jsonl**](bank/vqa.jsonl) 收录 **10 篇论文、19 幅整图、31 道问答**。选取可以直接从图中判断的形态、部位、可见性和面板差异。保留原图的拼图布局、箭头和字母。包内没有论文统计表、折线图或柱状图。

每题只读一幅 `image` 和一条 `question`，以 `answer` 为参考答案。图片路径相对 JSONL 所在目录。英文用 `question_en` 和 `answer_en`。追溯论文、图号和面板时查 `source`，这些信息不送入模型。

其中 **4 幅**含模拟失真或模拟环纹，已在 Excel 和 `source.origin` 标明。多题可共用一幅图，题数不能当作病例数。划分数据时按 `source.paper_id` 分组，并检查跨论文重复图像。

## 2. 伪影知识文本

[**text.jsonl**](bank/text.jsonl) 收录 **23 个伪影及相关表现主题**，参考 21 项文献资料。每条写明类型、图像表现、可能的产生机制和区分方法。可直接读取 `text` 或 `text_en`，不需要配图。参考文献和定位线索见 `sources` 与 `source_note`。

两类内容均为依据论文整理的研究草稿，尚待专业复核（`reviewed: false`）。用于伪影分类前，需另行核对类别和严重程度标签。

[历史台账、实验计划与完整溯源资料](ARCHIVE.md)　·　[图像署名](bank/ATTRIBUTION.md)　·　运行 `python pipeline/two_sets.py` 可离线校验下载包。
