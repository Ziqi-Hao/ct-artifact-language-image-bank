# CT 伪影图像问答与知识文本

**[下载两类数据和原图（ZIP）](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_VQA_text.zip)**　·　[只看两页 Excel](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/bank/CT_VLM.xlsx)　·　[CT 伪影校正算法审查](docs/CT_CORRECTION_REVIEW.md)　·　[VLM 训练格式](docs/VLM_FORMATS.md)

完整解压后打开 `CT/CT_VLM.xlsx`。第一页看图答题，第二页查伪影知识。点击左侧蓝色主题进入新增短文，点击主题下方的题数进入问答区，再点「跳到分类练习」查看橙色标签的题目。紫色标签标出研究拓展题。Excel 用中文展示。两个 JSONL 文件每行保留同一条记录的中英文版本，译文不重复计数。

## 1. 论文原图 VQA

[**vqa.jsonl**](bank/vqa.jsonl) 收录 **10 篇论文、19 幅整图、31 道问答**。选取可以直接从图中判断的形态、部位、可见性和面板差异。保留原图的拼图布局、箭头和字母。包内没有论文统计表、折线图或柱状图。

每题只读一幅 `image` 和一条 `question`，以 `answer` 为参考答案。图片路径相对 JSONL 所在目录。英文用 `question_en` 和 `answer_en`。追溯论文、图号和面板时查 `source`，这些信息不送入模型。

其中 **4 幅**含模拟失真或模拟环纹，已在 Excel 和 `source.origin` 标明。多题可共用一幅图，题数不能当作病例数。划分数据时按 `source.paper_id` 分组，并检查跨论文重复图像。

## 2. 伪影知识文本

[**text.jsonl**](bank/text.jsonl) 收录 **23 个主题、3000 条双语文本**，共引用 69 项资料。其中有 **2092 段自然语言短文（69.7%）和 908 道纯文字题（30.3%）**。下表按记录计数。同一知识点可用于多个情境，跨类对照只计一次。

| 内容 | 数量 | 适合的用途 |
|---|---:|---|
| 原理短文 | 92 | 理解形成机制、易发条件、观察方法和对照情境 |
| 新编知识短文 | 184 | 每主题 8 段，覆盖形态、部位、影响、证据边界、物理机制、参数、校正和验证 |
| 参数与校正改写 | 161 | 从 115 道参数题、46 道校正题提取要点，保留原题编号 |
| 观察笔记 | 437 | 从单项教学情境梳理定位、鉴别、局部可见性和校正前后变化 |
| 同类情境对照 | 391 | 对比支持、不支持、证据不足以及不同范围的局部干扰 |
| 多种表现并存 | 358 | 汇集 58 道多表现题和历史库 300 条合成组合，保留各项观察线索 |
| 跨类辨析 | 469 | 67 对主题各 7 种读法，含不同部位、反例和复核要点 |
| 基础文献问答 | 184 | 扫描参数、解剖位置、相似表现、校正与验证各 46 题 |
| 研究拓展问答 | 160 | 25 道方法题、27 道结果题、59 道原理推断题和 49 道评估建议题 |
| 文字情境问答 | 230 | 根据合成的观察描述练习识别、证据判断、术语、复核和局部影响 |
| 分类专项问答 | 334 | 部位与形态、鉴别与反例、校正前后、参数与机制各 69 题，另有 58 道多伪影题 |

短文用 `format=passage`，文字题用 `format=qa`。两者都不配图。按 `topic_id` 查主主题，按 `kind` 查任务，按 `sources` 与 `source_note` 查出处。

**先读核心短文**。在解压后的 `CT` 目录运行 `python vlm_examples.py passage --collection core --out core_zh.jsonl` 可导出 276 段原理与新编短文。只看本批新编的 184 段用 `python vlm_examples.py passage --kind lesson`。在仓库根目录将脚本改为 `pipeline/vlm_examples.py`。

**本次增加的 2000 段**中，184 段是新编的知识归纳，161 段源于旧题，1655 段是基于既有材料的观察与对照练习。它们有共用的描述、来源和问题，不宜按 2000 份独立证据计算。未新增临床病例、论文图片或已验证的图像标签。[生成方式、溯源与训练切分](docs/VLM_FORMATS.md#新增短文如何生成)

**先做伪影分类**可从 334 道专项题开始。它们是参照 42 项资料编写的教学情境和条件推演，没有新增患者、图像或实测值。鉴别题的「支持」「不支持」「证据不足」各 23 道。多伪影题包含 55 道双表现、3 道三表现，按一题一条计数。校正题保留了「当前未见」和「无法单独判断」的区别。

在解压后的 `CT` 目录运行 `python vlm_examples.py qa --kind classification --out classification_zh.jsonl` 可导出专项题。用 `python vlm_examples.py qa --focus mixed --topic metal_dental` 预览涉及牙科材料的多伪影题。筛选时会匹配每一项表现。[各子任务的标签与用途](docs/VLM_FORMATS.md#分类专项如何使用)

**带校正研究审查字段的 206 题**包括 46 道基础校正题和 160 道研究拓展题。拓展题引用 52 项资料，其中 8 道教学演算的数值为假设。校正后的图像仍需独立判断残余伪影、目标可见性和新增异常。[审查文档](docs/CT_CORRECTION_REVIEW.md)逐类说明了证据与局限。

在解压后的 `CT` 目录运行 `python vlm_examples.py qa --kind study --out study.jsonl` 可导出新增 160 题。加 `--basis method result` 仅选其中 52 道方法和结果题。用 `--role algorithm` 单独筛选全库 33 道算法原理题。在仓库根目录把脚本路径改成 `pipeline/vlm_examples.py`。

两类内容均为依据论文整理的研究草稿，尚待专业复核（`reviewed: false`）。用于伪影分类前，需另行核对类别和严重程度标签。

[历史台账、实验计划与完整溯源资料](ARCHIVE.md)　·　[图像署名](bank/ATTRIBUTION.md)　·　运行 `python pipeline/two_sets.py` 可离线校验下载包。
