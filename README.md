# CT 伪影图像问答与知识文本

**[下载两类数据和原图（ZIP，约 3.9 MB）](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_VQA_text.zip)**　·　[只看两页 Excel](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/bank/CT_VLM.xlsx)　·　[CT 伪影校正算法审查](docs/CT_CORRECTION_REVIEW.md)　·　[VLM 训练格式](docs/VLM_FORMATS.md)

完整解压后打开 `CT/CT_VLM.xlsx`。第一页看图答题，第二页查伪影知识。点击主题下方的「查看 18 道题」即可跳到问答区。Excel 用中文展示。两个 JSONL 文件每行保留同一条记录的中英文版本，译文不重复计数。

## 1. 论文原图 VQA

[**vqa.jsonl**](bank/vqa.jsonl) 收录 **10 篇论文、19 幅整图、31 道问答**。选取可以直接从图中判断的形态、部位、可见性和面板差异。保留原图的拼图布局、箭头和字母。包内没有论文统计表、折线图或柱状图。

每题只读一幅 `image` 和一条 `question`，以 `answer` 为参考答案。图片路径相对 JSONL 所在目录。英文用 `question_en` 和 `answer_en`。追溯论文、图号和面板时查 `source`，这些信息不送入模型。

其中 **4 幅**含模拟失真或模拟环纹，已在 Excel 和 `source.origin` 标明。多题可共用一幅图，题数不能当作病例数。划分数据时按 `source.paper_id` 分组，并检查跨论文重复图像。

## 2. 伪影知识文本

[**text.jsonl**](bank/text.jsonl) 收录 **23 个主题、506 条双语知识文本**，共引用 60 项资料。每个主题有 4 段短文和 18 道纯文字题。

| 内容 | 数量 | 适合的用途 |
|---|---:|---|
| 原理短文 | 92 | 理解形成机制、易发条件、观察方法和对照情境 |
| 文献知识问答 | 184 | 扫描参数、解剖位置、相似表现、校正与验证各 46 题 |
| 文字情境问答 | 230 | 根据合成的观察描述练习识别、证据判断、术语、复核和局部影响 |

原理短文用 `format=passage`，两类文字题共 414 道，均用 `format=qa`。文字问答只用问题和答案，不配图。按 `topic_id` 查主题，按 `kind` 查任务，按 `sources` 与 `source_note` 查出处。

**校正相关的 46 道题**中，16 道讲算法，11 道讲评估建议，8 道讲适用局限，6 道讲采集与重建设置，4 道讲研究结果，1 道讲训练数据构造。Excel 问答区左栏已标明用途。校正后的图像仍需独立判断残余伪影、目标可见性和新增异常。[审查文档](docs/CT_CORRECTION_REVIEW.md)逐类说明了证据与局限。

在解压后的 `CT` 目录运行 `python vlm_examples.py qa --role algorithm` 可预览算法题，加 `--out algorithms.jsonl` 导出这 16 题。用 `python vlm_examples.py qa --kind reduction --out reduction.jsonl` 导出全部 46 题。在仓库根目录使用 `python pipeline/vlm_examples.py` 加上相同参数。

两类内容均为依据论文整理的研究草稿，尚待专业复核（`reviewed: false`）。用于伪影分类前，需另行核对类别和严重程度标签。

[历史台账、实验计划与完整溯源资料](ARCHIVE.md)　·　[图像署名](bank/ATTRIBUTION.md)　·　运行 `python pipeline/two_sets.py` 可离线校验下载包。
