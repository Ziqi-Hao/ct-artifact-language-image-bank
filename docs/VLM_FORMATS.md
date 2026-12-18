# 用这两类数据训练 CT 伪影模型

## 先决定模型要学什么

若首项任务是**看图判断伪影类别**，核心监督应来自图像和经核对的类别。文字 QA 适合教模型用词、辨别相似表现和表达证据不足。学会读一段已经描述了条纹的文字，不能证明模型能从像素里找到条纹。

- **生成式 VLM** 可用「原图＋问题 → 简短答案」练习视觉问答，用纯文字 QA 辅助指令训练。监督微调时只计算助手回答部分的损失。可先从 276 段核心短文选材，作为检索、编题和文本消融的起点。只有视觉模块参与更新时，无图文本通常无法直接训练该模块。
- **图像分类器** 优先准备同一标注规范下的图像和类别。若一张图有多个伪影，应明确多标签规则，未确认的类别不能直接填阴性。若一个 Figure 有多个对照面板，先标明评估面板再按图像单位训练。
- **CLIP 类双编码器** 可把经过筛选的可见形态描述用作类别提示词，与图像嵌入比较。纯文字问答缺少视觉输入，无法独立提供图文对齐监督。

[LLaVA-Med](https://arxiv.org/abs/2306.00890) 的训练先对齐医学图像和概念，再做多模态指令微调。[Qwen2-VL 的训练说明](https://arxiv.org/html/2409.12191v2) 展示了纯文字对话与多模态对话共同参与指令微调的做法。[CLIP](https://arxiv.org/abs/2103.00020) 则提供了利用类别文本做图像识别的思路。这里的分工是本项目的建议，尚未通过本库的分类实验验证。

## 如何读取

在解压后的 `CT` 目录运行以下命令。在仓库根目录运行时，将脚本名改成 `pipeline/vlm_examples.py`。只依赖 Python 3.10 以上版本的标准库。省略 `--out` 会预览一条，指定文件名会写出所有匹配行，并保留已有同名文件。

```sh
python vlm_examples.py passage --topic metal_dental
python vlm_examples.py passage --collection core --out core_zh.jsonl
python vlm_examples.py passage --kind lesson --lang en --out lessons_en.jsonl
python vlm_examples.py passage --collection new --one-per-family --out reduced_zh.jsonl
python vlm_examples.py passage --kind distinction --topic motion_breath --aspect anchors
python vlm_examples.py passage --kind finding --aspect post --topic mar_lucency
python vlm_examples.py qa --kind classification --out classification_zh.jsonl
python vlm_examples.py qa --focus diff --lang en
python vlm_examples.py qa --focus mixed --topic mar_lucency
python vlm_examples.py qa --focus post --out comparison_zh.jsonl
python vlm_examples.py qa --role algorithm
python vlm_examples.py qa --role validation --lang en
python vlm_examples.py qa --kind reduction --out reduction_zh.jsonl
python vlm_examples.py qa --kind study --out study_zh.jsonl
python vlm_examples.py qa --kind study --basis method result --out study_methods_results.jsonl
python vlm_examples.py qa --kind study --topic metal_dental --lang en
python vlm_examples.py qa --origin authored_scenario --lang en
python vlm_examples.py vqa
```

以 `ring_multiple.reduction1` 为例，文字题会导出为一轮对话，包含一问一答。

```json
{
  "messages": [
    {"role": "user", "content": "稀疏模型怎样分离引起环纹的异常？"},
    {"role": "assistant", "content": "把实测投影写成理想投影与通道误差之和，对误差加稀疏约束。只有部分模型还假设同一通道的误差不随角度变化。"}
  ]
}
```

视觉题 `Q002` 会保留论文整图和面板定位信息。

```json
{
  "messages": [
    {"role": "user", "content": [
      {"type": "image", "image": "figures/R008-F04.jpg"},
      {"type": "text", "text": "A 和 B 中，哪一幅更容易辨认舌体轮廓？"}
    ]},
    {"role": "assistant", "content": "B。舌体轮廓清楚，A 中横穿口腔的粗大暗带在 B 的舌体区域不明显。"}
  ]
}
```

脚本输出通用示例。图像路径以原始 JSONL 所在目录为基准。接入实际模型时用对应的图像处理器和对话模板编码，按照模板处理图像占位符。推理时只送用户消息，助手回答只用于监督或评分。避免将 `text.jsonl` 的整行直接当提示词，问答行的 `text` 已经合并了题目和答案。

## 新增短文如何生成

当前共有 3000 条纯文本，含 2092 段短文和 908 道问答。以下集合相互重叠。命令中的 `--out` 会导出面向模型的文本，来源与分组保存在原始 JSONL 中，先完成分组再导出。

| 选择条件 | 段数 | 适用场景 |
|---|---:|---|
| `passage --collection core` | 276 | 92 段原有短文和 184 段新编短文，含原有的教学示例 |
| `passage --kind lesson` | 184 | 只读新编的知识归纳与质控建议 |
| `passage --collection new` | 2000 | 所有新增段落，含下述改写及衍生情境 |
| `passage --collection new --one-per-family` | 1013 | 每个新增练习组按文件顺序取首段，适合快速检查，仍有共享句子 |
| `passage --collection scenarios` | 1655 | 观察、对照、并存与辨析练习 |

在仓库中运行 `python pipeline/build_passages.py`，脚本读取原有 1000 条记录、历史双语观察库和 `pipeline/passages/` 的编写材料，重建新增部分。首次发布时前 1000 条及图像问答均保持原样。中文和英文以同一条记录为单位。短文第一行是索引主题，第二行是正文。主题可以是候选类别、反例或辨析的一方，不能直接作为阳性标签。

| 类型 | 生成与复核方法 |
|---|---|
| `lesson` | 每主题 8 段，依据旧库引文归纳。形态、部位、局部影响、证据边界和物理机制可按 `--aspect shape / location / impact / ambiguity / physics` 分别选择。参数、校正和验证分别用 `parameter`、`correction`、`validation`。 |
| `context` | 161 道旧题改写为小标题加陈述。原理推断 78 段、原题归纳 45 段、文献方法 21 段、评估建议 11 段和文献结果 6 段。保留原题的适用条件与证据层级。 |
| `finding` | 每主题 19 条，使用已有观察材料、部位题、鉴别题与处理前后题。术语题同时保留口语和专业描述。 |
| `contrast` | 每主题 17 条，将两个独立教学例并列，比较证据、局部显示、处理效果或解剖位置。甲乙两例之间没有随访关系。 |
| `joint` | 58 条来自多表现题，300 条来自历史库预设组合。后者的 `passage.archive_id` 指向仓库的 `data/v2/ct_qc_bilingual.jsonl`。两种表现可以共同存在，不能由组合推断发生率。 |
| `distinction` | 67 组主题对照各 7 段，分别比较定位、部位、可见性、证据不足、反例、机制和复核。两段并列描述按独立情境理解。 |

**逐条溯源**。例如 `metal_dental.finding017` 的 `passage.reference_ids` 指向 `metal_dental.post01`，原题给出假设的校正前后所见、`classification.change` 与原理依据。教学例中的条纹数量和部位由编写者设定，不能作为论文观测值引用。查找原始材料用完整 ID，Excel 同主题的引用省略主题前缀。蓝字打开主要参考资料，其余资料在 JSONL 的 `sources`。

**防止泄漏**。新增段落通过 `passage.topics` 标明相关主题，`passage.basis` 标明证据性质，`passage.family` 连接同组练习，`passage.authored_units` 标示共用的编写材料。以原始题、教学场景或论文为单位先选定独立测试集，再剔除引用任何留出材料的训练段落。检查直接和间接引用、共用短文、原始 `seed_family`、双语版本及论文 URL。只按 `family` 去重仍可能让同一原句进入两侧。对于组合数据，如果无法安全切分，可只作训练候选，并用外部独立图像进行最终评价。

**建议的首轮实验**。先用经审核的图像与标签建立基线，再分别加入核心短文、纯文本 QA 以及两者的组合。控制视觉样本曝光、优化步数和可训练模块，尽量匹配文本 token。对照结果决定是否采样衍生练习。文件里的数量比例不规定训练权重。

## 原有文本的生成与追溯

- 92 条 `literature_synthesis` 保留原有中英文短文。短文的 `text` 含标题与正文。
- 344 条 `literature_qa` 由 184 道基础题和 160 道研究拓展题组成。基础题覆盖 `parameter`、`anatomy`、`differential`、`reduction`，新增题用 `kind=study`。题目和答案按论文与成像原理编写。
- 230 条 `authored_scenario` 使用项目原有的 230 条双语描述编题。按 `seed_id` 可在仓库的 `data/v2/authored.jsonl` 回查原句，按 `reference_id` 在同一文本文件回查有关原理。包括 46 道表现识别、69 道证据判断、23 道术语改写、23 道复核题和 69 道局部影响题。证据判断的支持、不支持和证据不足各 23 道。
- 334 条 `authored_classification` 根据伪影原理、成像条件和对照关系另行编写。每题以 `reference_ids` 指向同库的观察方法或原理段落，按 `sources` 和 `source_note` 回查文献。42 项资料用于支持基础原理。描述中的部位组合、模拟数值、结果和处理前后差异是教学设定。
- `teaching_example=true` 标明编写的情境或假设演算。参考论文为原理提供依据，情境不代表论文患者。所有记录均待专业复核。类别、来源、情境家族和审核字段只用于追溯、分组和过滤。

## 分类专项如何使用

`--kind classification` 选取 334 道分类练习。用 `--focus` 单独选择下列任一组，无须同时指定 kind。切换语言请用 `--lang en`。这些题用于训练文字判断和描述，视觉分类效果要用独立图像验证。

| 子任务 | 数量 | 读题与评分 |
|---|---:|---|
| site | 69 | 根据部位、形态和必要的对照条件，给出最符合的表现及依据。包括患者场景和体模设定。 |
| diff | 69 | 判断指定候选类别。支持、不支持和证据不足各 23 道，每个主题各一道。 |
| mixed | 58 | 55 道有两项表现，3 道有三项。按叙述顺序逐项匹配，另可比较无序标签集合。 |
| post | 69 | 判断同一目标处理前后的变化，尤其注意基线遮挡、体位或采集时相改变。 |
| param | 69 | 给定参数变化，解释形成机制、变化方向或无法归因的原因。 |

**字段说明。** `topic_id` 负责 Excel 归档。`classification.topics` 按叙述顺序列出涉及的主题，`--topic` 会匹配任一位置。多伪影题在 Excel 只出现一次。对 site 和 mixed，`classification.supported` 是本题支持的表现，未提及的其他类别保持未知。对 diff，问题中出现的是候选类别，按 `verdict` 读取 supported、unsupported 或 uncertain。对 param，不推断图像阳性。

对 post，按 `change` 区分减轻但有残余（reduced_residual，22 题）、仍存在且未见明显减轻（persistent，11 题）、新增表现（new_appearance，11 题）、当前条件下未见原表现（not_visible，7 题）和无法单独判断处理效果（indeterminate，18 题）。最后两者都不能自动作为整图阴性。没有可比基线时，即使能看到钉旁暗带，也不能确认是校正新增。

**训练示例。** `metal_star.mixed06` 同时描述了校正后杆外发散线、两杆间暗带和钉旁新暗隙。参考顺序为 `metal_star`、`metal_bridge`、`mar_lucency`。按最后一个主题检索也能找到这题。监督时只送入问题，标签数组、来源、题号和答案均应留在用户消息之外。

**防止泄漏。** 先在带元数据的 JSONL 内分组，再导出。若保留某个主题单独测试，检查所有 `classification.topics`，剔除训练中涉及该主题的混合题和对应原理段落。同组情境、中英文版本、同源论文及相关图像要放在同一侧。各子任务的问法有统一结构，不能用重合模板上的高分代替外部验证。

## 从伪影校正研究中提取了哪些问题

详见 [CT 伪影校正算法审查](CT_CORRECTION_REVIEW.md)。原 46 道校正题用 `--kind reduction`，新增 160 题用 `--kind study`。两组共 206 题，按 `--role` 选择教学用途，按 `--basis` 选择主要依据。多个依据之间取并集，不同参数之间取交集。只指定 `--role algorithm` 会得到 33 道题，再加 `--kind study` 则取其中新增的 17 道。`correction_review.input` 表示问题涉及的数据或条件。脚本不将这些信息或来源写入对话。

新增题引用 52 项资料。25 道方法题（method）和 27 道结果题（result）以论文报告为依据。59 道原理推断题（inference）和 49 道评估建议题（proposal）是基于文献的推理与验证设计，后两类中共含 8 道假设数值的教学演算。若只需新增题中的论文方法和报告结果，使用 `--kind study --basis method result`。按来源切分时，先在带 ID 和文献链接的原始文件里完成分组，再导出对话。

把“使用了校正算法”留作处理记录。逐幅判断残余伪影、指定目标可见性及处理后新增异常。将校正图直接配成阴性会把处理信息混入分类标签。情境题 `mar_lucency.case03` 和 `bone_band.case10` 仅对原种子的处理用词或可见性表述做了修订，旧版原句仍可按 `seed_id` 查阅。

| 研究方向 | 训练时要分辨的内容 | 可回查的论文与题号 |
|---|---|---|
| 金属投影修复 | 识别受影响的射线，理解先验归一化和插值局限 | [Meyer 等](https://pubmed.ncbi.nlm.nih.gov/21089784/) · `mar_lucency.reduction2` |
| 牙科条纹 | 口位、重建核和虚拟单能量会改变局部表现，按解剖部位核对 | [Bae 等](https://pmc.ncbi.nlm.nih.gov/articles/PMC7971535/) 与 [Risch 等](https://pubmed.ncbi.nlm.nih.gov/36897803/) · `metal_dental.parameter1` |
| 金属校正后新增伪影 | 条纹减轻时仍需检查骨缘是否新增缺口 | [Wayer 等](https://pmc.ncbi.nlm.nih.gov/articles/PMC6975108/) · `mar_lucency.differential1` |
| 运动补偿 | 全头刚性位移与局部软组织变形的区别 | [Jang 等](https://pubmed.ncbi.nlm.nih.gov/29194656/) 与 [Wu 等](https://pmc.ncbi.nlm.nih.gov/articles/PMC8511518/) · `motion_double.reduction2` |
| 束硬化 | 如何用投影一致性估计补偿 | [Tang 等](https://pubmed.ncbi.nlm.nih.gov/29863486/) · `bone_band.reduction2` |
| 环状伪影 | 固定通道偏差、投影误差分解与模拟环纹的边界 | [Kim 等](https://pubmed.ncbi.nlm.nih.gov/24921532/)、[Selim 等](https://pubmed.ncbi.nlm.nih.gov/35763462/) 与 [Hein 等](https://pubmed.ncbi.nlm.nih.gov/39842097/) · `ring_multiple.reduction1` |
| 去噪与分辨率 | 同时检查噪声、细节和低对比可检出性 | [Higaki 等](https://pubmed.ncbi.nlm.nih.gov/31818389/) · `quantum_mottle.reduction1` |
| 视野截断 | 扩展视野后需检查体表位置与 CT 值 | [Fonseca 等](https://pubmed.ncbi.nlm.nih.gov/33978240/) · `truncation.reduction2` |
| 风车与阶梯伪影 | 纵向补采样与跨心搏拼接是不同问题 | [Magonov 等](https://pubmed.ncbi.nlm.nih.gov/38227833/) 和 [Moser 等](https://pubmed.ncbi.nlm.nih.gov/38284879/) · `windmill.reduction2`、`stair_step.reduction2` |

## 怎样验证文字是否帮助了分类

1. **先切分，再导出**。在原始 JSONL 保留 ID 和来源。相同病例、整图和子图、校正前后、同一论文及跨论文重复图放在一起。中英译文和相同 `seed_family` 同组。若按论文留出测试，把引用该测试论文的文字也从训练中排除。单独做陌生主题测试时才按 `topic_id` 整体留出。
2. **用相同的视觉样本做对照**。固定视觉数据、初始模型、视觉样本曝光次数和评价集。先用视觉监督，再加入文献 QA，再加入情境及分类 QA。另报告总训练步数及文字 token 预算，避免把额外计算量误当作文本效果。不要按 908 比 31 的文件行数直接决定采样权重。
3. **用图像测试分类**。对独立且已审核的 CT 图像报告宏平均 F1、每类召回率和混淆情况。比较有图、遮图和打乱配图后的表现，检查模型是否依赖题干和面板文字。图像类别、目标显示是否受限、临床严重程度分开评估。
4. **当前边界**。19 幅整图对应 31 个研究问答，其中 4 幅含模拟成分。这个规模适合验证读取、标注和对照流程。正式分类指标需要独立、经审核的图像样本。本次没有训练模型或报告准确率。
