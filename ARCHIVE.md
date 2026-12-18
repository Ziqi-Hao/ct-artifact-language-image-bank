# 历史资料与实验记录

以下是 2026-12-15 版的统计、台账和实验说明。[返回当前两类数据](README.md)

**CT 伪影图文库**　2026-12-15 · 中英双语 · 研究与复核版

**[下载伪影与对照精简包，约 6.9 MB](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_artifact_focus.zip)**　解压后打开 `index.html`。来自 7 个来源的 13 幅整图和 12 个独立子图对应 25 条双语候选，涉及牙科、植入物、运动与校正前后对照。包内附 CSV、JSONL、原图、来源和校验值，不含论文 PDF、统计表、折线图或柱状图。

这个项目记录每幅图出自哪篇文献、对应哪个面板、能支持什么描述，以及哪些判断仍缺证据。适合做伪影词表、检索原型和人工复核。所有图文描述都还没有专业审核结论。

[下载 Excel 台账](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/bank/CT_QC_ledger.xlsx)　·　[下载公开资料包](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/archive/refs/heads/main.zip)　·　[查看 155 项书目](literature/expanded/全部文献.md)　·　[来源与署名](bank/ATTRIBUTION.md)

下载仓库并解压，双击 `bank/gallery.html` 默认查看「伪影与对照」。Excel 首页右上角可直达同名工作表。网页支持来源号、图号、样本号和中英文关键词。单独下载 Excel 也能看内嵌缩略图，查看 PDF 和原图需要保留相对路径。

## 数据总览

[Excel 台账](bank/CT_QC_ledger.xlsx) 第一张表列出了全库和 GitHub 的数量。每组中文、英文合计一次，三个类别的单位不同，分别统计。

| 数据类型 | 全库已取得 | GitHub 可用 | 仅本地 | 统计方式 |
|---|---:|---:|---:|---|
| 图文对 | 140 组 | 96 组 | 44 组 | 有图且有双语候选描述，按 V 号计。同图可有多条描述 |
| 纯文本 · 主库 | 1,377 条 | 1,377 条 | 0 条 | 230 条逐条编写，1,147 条规则组合 |
| 纯图像 · 筛选后待配文 | 3 幅 | 3 幅 | 0 幅 | 仅保留 R097-F03、R100-F01、R128-F02 的重建画面，含标记或混合面板 |

另有 24 条独立试点对照，**含试点共 1,401 条纯文本**。44 条仅本地有图的记录在 GitHub 保留文字索引，不重复计入纯文本。已配文的子图归到对应的整图，39 条没有取得图片的登记记录不计入图像。

此前把全部 258 幅未配文整图计为纯图像。复查后有 255 幅仅保留归档索引，包含 136 幅图表与统计、59 幅方法与示意、45 幅混合图与标注和 15 幅文档与其他。本次从公开图片目录移出其中 169 幅，另 86 幅原本仅在本地。保留论文原件内的图表供溯源。

140 组图文候选中有 68 组属于 CT 示例，GitHub 可用 55 组。[伪影与对照清单](bank/audit/ct_focus.jsonl) 从这 55 组中选了 25 组，排除了明确印有模型答案的图以及只描述设备、测量或一般图像质量的记录。保留必要的对照图和面板标记。上述候选仍待专业复核，不能当作独立病例数或已审核的训练标签。

## 第一项任务 · CT 伪影分类

在相同视觉编码器和标注预算下，加入条纹走向、形态和纹理描述，能否比只用类别名更准确地识别伪影？[分类实验方案](experiments/CT_classification_first/README.md) 给出了训练目标、消融实验和评测方法。优先比较纯视觉分类头、仅类别名、类别名加形态描述和错配描述四组。可另用 DINOv2 加线性分类头作为独立基线。

| 材料 | 内容 | 下载 |
|---|---|---|
| [分类实验](experiments/CT_classification_first/) | [9 个双语形态原型](experiments/CT_classification_first/class_prompts.jsonl)、45 条观察句索引、[8 个业务组的证据要求](experiments/CT_classification_first/coverage.jsonl)及构建脚本 | [分类 ZIP](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_classification_first.zip) |
| [VLM 辅助测试](experiments/CT_VLM_pilot/) | [140 条复核建议](experiments/CT_VLM_pilot/generated/review_queue.jsonl)、[54 个中英测试问题](experiments/CT_VLM_pilot/generated/questions.jsonl)、独立参考答案草案及评分脚本 | [VLM ZIP](https://github.com/Ziqi-Hao/ct-artifact-language-image-bank/raw/refs/heads/main/experiments/CT_VLM_pilot.zip) |

目前单层轴位原型涉及 6 个业务组。按现有字典，环状纹理需连续层面，重建平面异常需 MPR。图文候选均待专业复核，尚未训练分类器。VLM 辅助测试用于检查换图、换目标和缺少参照时的回答，不能代替分类性能评测。

两个小包使用仓库已有的图文数据。从仓库根目录执行下列命令即可将重建结果写到本地 `outputs/`，保留原始清单。需要 Python 3.10 或更高版本。

```bash
python -X utf8 experiments/CT_classification_first/build_prompts.py . outputs/rebuilt/classification
python -X utf8 experiments/CT_VLM_pilot/prepare.py . --out outputs/rebuilt/vlm
```

## 先看一个例子

| V001 · 常规扫描 | V002 · 张口位 | V003 · 常规扫描加 O-MAR |
|---|---|---|
| <img src="bank/panels/R008-F04-A.png" width="212" alt="图 4A，常规扫描"/> | <img src="bank/panels/R008-F04-B.png" width="212" alt="图 4B，张口位"/> | <img src="bank/panels/R008-F04-C.png" width="212" alt="图 4C，常规扫描加 O-MAR"/> |
| 活动舌几乎被遮挡 | 活动舌显示清楚 | 条纹范围缩小，仍有残留 |

子图取自 Bae 等 2021 年 [PLOS ONE 论文](https://doi.org/10.1371/journal.pone.0248696)第 10 页的[图 4](bank/figures/R008-F04.jpg)，依原版面分成四块并保留字母。[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。表中描述是项目编写的中文简述。

沿着 [R008 来源卡](bank/records/R008.txt) → [原始 PDF](bank/papers/R008.pdf) → [整图](bank/figures/R008-F04.jpg) → [双语记录](bank/audit/pairs.jsonl) 可检查证据。旧试点 E02 询问左侧舌缘中段，论文图注只支持活动舌这一范围。旧句和新图保留关联，未作逐句配对。

## 这次收录了什么

| 单位 | 研究台账 | GitHub 公开版 |
|---|---:|---:|
| 书目 | 147 篇论文、5 本书、3 份报告或标准 | 全部 155 项 |
| 本地已取得正文的论文 | 71 篇，含 2 篇仅有预印本 | 42 篇 PDF，另有 31 份配套 XML |
| 整图编号 | 421 条，其中 382 幅有图，39 条只取得图注 | 421 条索引，86 幅有图，含 83 幅已配文整图 |
| 单独保存的子图 | 12 张 | 12 张 |
| 双语候选描述 | 140 条，覆盖 40 个来源、124 幅整图 | 140 条全保留，其中 96 条有仓库内图片 |
| 旧版双语合成文本 | 1,377 条 | 全量，含父句、组合规则、底稿和行号 |
| 试点对照 | 8 组共 24 条 | 全量，含证据不足说明 |

同一篇文章可以同时有 PDF 和 XML。整图数量包含统计图、方法图和其他资料。一个图组可以有多条说明，不能把以上数字当作患者数、独立病例数或训练样本量。

**完整性边界**　76 篇论文仍未取得本地正文。296 幅图片仅留本地，其中 255 幅因题材归档，41 幅已配文整图未随仓库发布。另有 39 条连本地也缺图。具体情况见 [逐来源范围](bank/audit/scope.jsonl) 和 [下载记录](bank/audit/downloads.json)。全文、目录、试读、作者稿、预印本各自标明。

## 快速使用

```bash
git clone https://github.com/Ziqi-Hao/ct-artifact-language-image-bank.git
cd ct-artifact-language-image-bank
python pipeline/verify.py
python pipeline/fetch_sources.py --offline --public --figures
```

以上检查使用 Python 3.10+ 标准库。每条图文记录含中英文、图号、面板、来源、显示条件、用途、边界、稿件位置和 SHA-256。以下代码读取优先复核的 25 条记录，保留参照与目标的输入顺序。

```python
import json
from pathlib import Path

bank = Path("bank")
rows = [json.loads(s) for s in (bank / "audit/ct_focus.jsonl").read_text(encoding="utf-8").splitlines()]
for r in rows:
    print(r["id"], [bank / f for f in r["input_files"]], r["where"], r["zh"], r["en"])
```

同一幅图的子图、不同重建和同源改写要放在同一侧切分。先按 `family` 分组，再核实跨文献重用和患者重复。算法热图、设备照片、定位像、模拟伪影、体模与患者图不要混用。所有候选的 `training_eligible` 均为 `false`。项目未提供经临床审核的图像金标准，不能由单张选图推断整套检查的可用性。

## 目录与文档

| 入口 | 内容 |
|---|---|
| [bank](bank) | 离线图库、Excel、论文、原图、子图、来源卡与审计表 |
| [数据字典及复核流程](docs/DATA_GUIDE.md) | 样本边界、恢复命令、生产与变更记录 |
| [图文样本](bank/audit/pairs.jsonl) · [图件登记](bank/audit/figures.jsonl) · [文档索引](bank/audit/documents.jsonl) | 可编程读取的逐条记录 |
| [文本](data/v2) · [逐句溯源](provenance/lineage.jsonl) · [生成规则](src/build_v2.py) | 230 条 AI 逐条编写的底稿及 1,147 条程序组合文本 |
| [文献库](literature/expanded) · [书籍清单](books/书籍下载清单.md) | 论文与图书的 DOI、章节、检索入口和阅读建议。书籍原件路径按本地包记录 |
| [交接手册](docs/CT_artifact_handout.pdf) · [研究报告](docs/CT_artifact_research_report.pdf) | 早期研究资料，公开版已去除本机绝对路径 |
| [研究审计](phase1_research_2026-12-08/DATA_AUDIT.md) · [固定植入物](phase2_fixed_implant_2026-12-08/RESULTS.md) · [模型比较](phase3_model_review_2026-12-08/RESULTS.md) · [消融实验](phase4_anchor_support_ablation_2026-12-09/RESULTS.md) | 早期独立实验的计划、结果、局限和复现说明 |
| [pipeline](pipeline) · [work_ledger](work_ledger) | 当前发布、核验脚本及历史采集和台账工具 |

本库对第三方材料保留原署名和许可。公开版收录符合本次 CC BY 4.0 筛选条件的文件。其余材料保留原始链接、版本与校验值。引文、图注和双语候选分别保存，不自动取得其他用途的许可。
