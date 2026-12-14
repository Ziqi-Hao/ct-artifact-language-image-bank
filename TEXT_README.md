# CT 质控文本库 v0.1

本版为新编双语草案。未获得原 23 条语料及正式 8 类字典。23 条覆盖可见表现、部位亚型和重建效应，允许重叠。8 组仅供检索和讨论，不能直接当互斥标签。所有示例均为虚构文本，未使用患者数据，未经读片专家验证。

## 文件与用法

- data/ct_artifacts_vlm_corpus.jsonl 每行一个原型。优先用 prototype_zh 或 prototype_en 编码。几何描述为中文。cot_sentence_zh 为兼容旧字段的可核查证据摘要。不要把反例、核对提示拼进正向向量。
- configs/artifact_23_to_8.json 为暂定映射。group_draft 是导出快照。修改 data/draft.psv 第二列和脚本 groups 后运行 python src/build_text.py 同步导出。源表列依次为 ID、组、中文名、英文名、中英文表现、形态、反例、复核提示、易混 ID、证据类型、参考索引。
- data/contrast_pairs_zh.jsonl 给出视觉描述、候选名、易混名与反例。反例只针对当前判断。易混类型可能共存或属于上下位关系，禁止自动作为互斥负样本。同一原型的改写不可拆分用作独立评测。
- data/quality_anchors_zh.jsonl 包括伪影程度及三个暂拟显示维度，每维 0–3 由影响小到大。无证据填 uncertain，不能填 0。程度相对当前任务和目标定义。噪声和对比为主观可见度，不能替代物理 SNR、CNR。未确认业务 4×3 定义，不设自动合格阈值。
- data/qc_examples_zh.jsonl 为简化槽位样例。先明确目标，再核查关键层与邻层。snr_acceptable 仅指示例中对噪声可接受度的主观判断。affects_target 专指伪影对目标的影响。单层证据不足保留 review。
- data/references.json 为主题参考文献索引。文字独立编写，文献不代表对本分类、分级或具体例句的背书。

## 证据边界

只有 axial 组可直接作为普通单层形态描述候选，不能据此断定成因。其余应匹配 evidence 对应的输入条件。体模条目不用于患者判断。没有匹配候选时保留未知，不能强制归入最相似类别。
