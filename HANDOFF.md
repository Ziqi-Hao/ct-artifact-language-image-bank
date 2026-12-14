# HANDOFF: CT 序列质量控制（CT QC）与伪影检测多模态系统

## 1. 项目背景与核心目标
- **业务目标**：构建面向 CT BU 的自动化 CT 质量控制（QC）系统，最终判定单个 CT 序列是否可用（取决于关键解剖结构显示是否清晰），并输出结构化质控报告。
- **近期交付目标（最高优先级）**：完成至少 **2 个核心子项目** 的量化评测报告：
  1. **子项目一（步骤 1）**：2D 切片伪影多分类（8 类）与严重程度分级（4 类：无/轻/中/重）。
  2. **子项目二（步骤 4）**：信噪比（SNR）与对比度可接受度评估（4×3 类 / 二分类可接受度）。
- **核心架构原则（感知与推理解耦）**：
  - **底层视觉判别（步骤 1、2、4）**：优先使用专属视觉编码器（ViT / ConvNeXt-V2）或轻量双向多模态表征模型（EmbeddingGemma 2 439M），避免用生成式 VLM 做纯选择题（MCQ）微调导致语言先验压倒视觉特征与梯度稀疏。
  - **解剖定位（步骤 3）**：结合 3D 堆叠 + TotalSegmentator（若 2D 切片可还原为完整序列）或 2D 器官分割/部位文本先验。
  - **序列汇总与报告（步骤 5）**：采用 **报告完形填空（Report Slot-Filling）** + 确定性规则判定序列可用性，必要时用轻量 LLM 渲染最终可读总结[cite: 1, 2, 3, 6, 7]。

---

## 2. 业务五步流水线与接口规范

| 步骤 | 任务内容 | 推荐模块 | 核心输出 | 评估指标 |
| :--- | :--- | :--- | :--- | :--- |
| **Step 1** | 伪影有无、类别（8 类）、程度（4 级） | 共享 ViT 多头 / EmbeddingGemma 2 | `artifact_types`, `severity` | PR-AUC, F2-Score, Macro-F1 |
| **Step 2** | 伪影大致空间位置 | Patch 空间注意力 / 九宫格映射 | `location_zone` | 空间定位匹配率 |
| **Step 3** | 是否影响主要器官 | TotalSegmentator 掩码交集 / 部位先验 | `affects_major_organ`, `affected_organs` | 掩码 IoU / 准确率 |
| **Step 4** | 信噪比（SNR）与对比度评估（4×3 类） | 共享视觉主干 + HU 统计 MLP | `snr_acceptable`, `contrast_acceptable` | Recall, PR-AUC |
| **Step 5** | 关键切片判定与序列级质控报告 | 两阶段漏斗筛选 + 规则树 / 轻量 VLM | `is_key_slice`, `overall_usable`, Cloze 报告 | 序列级漏报率 (FN) |

[cite: 2, 3]

---

## 3. 数据现状、预处理红线与合规白名单

### 3.1 当前私有数据
- 规模：约 **5,000 张 2D CT 切片**（Agent 启动后首要任务是审计数据格式、类别分布及是否可按 Patient/Series ID 还原为 3D 序列）[cite: 3, 4]。

### 3.2 图像预处理强制规范（严禁直接线性缩放 HU 或用单窗位）
- **场景 A：原始 DICOM / `.npy`（保留原始 HU 值）**
  - **R 通道（超宽金属与骨窗）**：`[-1000, 3000]` HU（严禁在 1024 HU 截断，否则金属植入物与致密骨混为一团）。
  - **G 通道（标准软组织窗）**：`[-135, 215]` HU（捕捉束硬化暗带、环状波纹与低对比度噪声）。
  - **B 通道（高频纹理/边缘通道）**：Sobel 梯度幅值图或 Laplacian 高通残差图（或肺窗 `[-1350, 150]` HU），严禁全局使用 `[0, 80]` 脑窗。
- **场景 B：已导出的 8-bit 灰度图（PNG/JPG，无 HU 值）**
  - 严禁简单复制 `[I, I, I]`；必须构造：**R = 原图 `I`**，**G = 自适应直方图均衡化 `CLAHE(I)`**，**B = 方向梯度 `Sobel(I)`**[cite: 3, 6]。

### 3.3 外部数据扩充与商用合规红线
- **🟢 绿灯区（允许直接进入商业训练集）**：
  - `NIH DeepLesion`（Public Domain / CC0）：配合 `scikit-image` Radon/iRadon 正反投影或开源 `XCIST`（BSD/Apache 协议）物理合成金属、环状、运动伪影预训练数据。
  - `TotalSegmentator v1/v2`（CC-BY 4.0）：抽取天然伪影切片及器官掩码。
  - `TCIA` 中明确标记 `CC-BY 3.0 / 4.0` 的子集（如部分 Mayo LDCT，严禁逆向识别患者身份）。
- **🔴 红灯区（严禁进入商业模型训练权重，仅限内部零样本盲测参考）**：
  - `RSNA Kaggle` 系列（CC BY-NC-SA）、`M3D-Data / RadFM`（CC BY-NC）、`AAPM CT-MAR` 数据包（Research Only）[cite: 4, 6]。
- **训练策略**：若引入公开/合成数据，严禁与 5k 私有数据直接混洗硬训；必须采用 **“公开/合成数据预训练 -> 5k 私有数据微调与阈值校准”**，验证集严格仅使用私有真实数据[cite: 4]。

---

## 4. 三条并行技术路线（按优先级推进）

### Track A：单 ViT 多任务共享主干（最优先 Baseline，本周必跑通）
- **架构**：1 个共享预训练视觉主干（`DINOv2` / `SigLIP-ViT` / `ConvNeXt-V2-Base`）+ 3 组独立预测头（避免 $8\times 4\times 12$ 笛卡尔积）：
  - `head_artifact`：8 维（互斥用 `CrossEntropy/FocalLoss`，多标签用 `BCEWithLogitsLoss`）。
  - `head_severity`：4 维（无/轻/中/重；对“无伪影”样本使用 Masked Loss 避免梯度冲突）。
  - `head_snr`：`3 × 4` 维（3 个子维度各 4 级，或按业务确认的 12 类），可并联切片 HU 噪声方差/CNR 统计特征。
- **损失函数**：$\mathcal{L}_{\text{total}} = 1.5 \mathcal{L}_{\text{art}} + 1.0 \mathcal{L}_{\text{sev}} + 1.0 \mathcal{L}_{\text{snr}}$，可选加 MRL（嵌套维度 `128, 256, 512, 768`）与二阶球面均匀正则（Spread-out Loss）[cite: 3]。

### Track B：EmbeddingGemma 2 (439M) 轻量多模态对比学习（重点对比组）
- **模型裁剪**：加载 `EmbeddingGemma 2 (740M)`，卸载 `audio_tower` (305M)，保留 `vision_tower (167M)` + `mm_projector` + `bidirectional text backbone (271M)` + `Projection-only PLE`（共 439M）。（备选对照：`Qwen3-VL-Embedding`）。
- **双塔输入**：
  - Query 侧：三通道伪影敏感 CT 图 + 扫描元数据文本（部位、层厚）。
  - Candidate 侧：使用已抽取的 `data/ct_artifacts_vlm_corpus.jsonl` 中的 `name_zh + visual_zh + geometry` 作为静态类别原型向量。
- **训练配方**：全量解冻（或高秩 LoRA $r=32$）`vision_tower` 与 `mm_projector`；使用 **MRL 截断至 256/128 维** + **带难负样本加权的 InfoNCE**（混淆对权重 2.0~3.0）+ **SupCon** + **Spread-out Loss**。
- **推理漏斗**：阶段一用 `128 维 + N_vis=280` 极速初筛（Recall > 98%）；阶段二对疑似异常/关键切片切换 `768 维 + N_vis=1120` 精细复核[cite: 3, 6]。

### Track C：生成式 VLM 微调与完形填空报告（用于 Step 5 与可解释 CoT）
- **底座选型**：`MedGemma 1.5-4B` / `Qwen3-VL-4B` / `Qwen3.5-4B` / `Gemma 4 E4B`（商用友好协议）。
- **PEFT 强制配置**：
  - 严禁只训 LLM LoRA！必须配置 `modules_to_save=["merger"]`（Qwen）或 `["multi_modal_projector"]`（MedGemma）全量训练，并在 Vision Tower 的 Attention/MLP 挂载高秩 LoRA（$r=32, \alpha=64$）。
  - 必须开启 **Prompt Loss Masking**（User/Image Token 设为 `-100`，仅计算 Assistant 输出 Loss）。
- **数据构造（严禁纯 MCQ 选择题）**：
  - 借鉴 **NV-Reason-CT** 范式，利用 `data/ct_artifacts_vlm_corpus.jsonl` 的 `cot_sentence_zh` 和 `visual_zh` 合成 **“固定顺序阴性排除 + 阳性视觉确认 + 结构化完形填空（Cloze）”** 训练样本[cite: 2, 4, 6, 7]。

---

## 5. 质控报告完形填空 Schema（Step 5 输出标准）

```json
{
  "sequence_id": "SEQ_001",
  "body_part": "chest",
  "slice_level_slots": {
    "has_artifact": "yes | no | uncertain",
    "artifact_types": ["metal", "motion", "ring", "beam_hardening", "..."],
    "severity": "none | mild | moderate | severe | uncertain",
    "location_zone": "center | anterior | posterior | left | right | uncertain",
    "affects_major_organ": "yes | no | uncertain",
    "affected_organs": ["right_lung_lower_lobe"],
    "snr_acceptable": "yes | no | uncertain",
    "contrast_acceptable": "yes | no | uncertain",
    "is_key_slice": "yes | no",
    "needs_manual_review": "yes | no"
  },
  "sequence_level_slots": {
    "key_slices_usable": "yes | no | review",
    "overall_usable": "yes | no | review",
    "primary_fail_reason": "string",
    "summary_recommendation": "1-2句中文质控总结与处置建议"
  }
}

```



---

## 6. 评估指标体系（严禁仅看 AUROC）

由于正常切片占比极高，真阴性（TN）会造成 AUROC 严重虚高，所有实验必须统一输出：

1. **PR-AUC (AP)**：核心整体排序指标。
2. **Recall & $F_2$-Score**：质控初筛核心指标（漏报惩罚权重为误报的 2 倍，初筛阶段阈值向 `Recall >= 98%` 倾斜）。
3. **Macro-F1 & 混淆矩阵**：监控 8 类伪影在长尾分布下的均衡度。
4. **t-SNE / UMAP 特征聚类图**：用于可视化诊断易混淆伪影簇（如金属 vs 束硬化）。



---

## 7. 推荐代码仓库目录结构

```text
ct-artifact-qc/
├── configs/                  # 训练超参、窗位配置、8类与23类映射表
├── data/
│   ├── ct_artifacts_vlm_corpus.jsonl   # 已抽取的23类全谱系双语视觉语料库
│   ├── raw/                  # 原始私有5k切片与标注文件
│   └── processed/            # 预处理三通道图与划分好的 train/val/test（按患者/序列防泄露划分！）
├── src/
│   ├── audit_data.py         # Phase 0: 数据格式、HU分布、类别分布、序列完整度审计
│   ├── preprocess.py         # 三通道伪影窗 / CLAHE+Sobel 预处理管线
│   ├── synthetic_radon.py    # DeepLesion + Radon 物理伪影合成脚本（可选扩充）
│   ├── models/
│   │   ├── multitask_vit.py  # Track A: 单 ViT + 3 头 + MRL/Spread-out Loss
│   │   ├── embed_gemma2.py   # Track B: EmbeddingGemma 2 (439M) 对比学习分类器
│   │   └── vlm_lora_sft.py   # Track C: VLM 视觉+投影层解冻 CoT/Cloze 微调
│   ├── eval_metrics.py       # PR-AUC, F2, Recall@98%, 混淆矩阵, t-SNE
│   └── report_filler.py      # Step 5: 规则判定 + 完形填空 JSON/文本报告渲染
└── HANDOFF.md

```

---

## 8. 本地 Agent 立即执行任务清单（Step-by-Step）

请按以下顺序逐步执行，每完成一个 Phase 输出简要汇总日志：

* **Phase 0：环境与数据审计（先看数据再写模型）**
1. 检查本地 GPU 型号、显存及已安装依赖（`torch`, `timm`, `transformers`, `peft`, `scikit-image`, `pydicom`, `nibabel`）。
2. 编写并运行 `src/audit_data.py`，统计当前 5k 切片的：文件格式（DICOM/NPY vs PNG/JPG）、HU 值范围、8 类伪影/4 级程度/4×3 SNR 的精确样本分布、是否存在患者/序列 ID（**必须按 Patient/Series ID 划分 Train/Val/Test，严禁同一序列切片跨集泄露**）。


* **Phase 1：语料落盘与预处理管线**
1. 将已抽取的 23 类 CT 伪影 JSONL 语料写入 `data/ct_artifacts_vlm_corpus.jsonl`，并建立 `23 类 -> 业务 8 类` 的映射配置文件。
2. 根据 Phase 0 审计结果实现 `src/preprocess.py`，随机抽样 10 张生成三通道可视化拼图，人工/自动核验金属极值与软组织细节未被截断。


* **Phase 2：跑通 Track A（单 ViT 多任务 Baseline）**
1. 实现 `src/models/multitask_vit.py`（默认先用 `vit_base_patch16_224` 或 `convnextv2_base`）。
2. 跑通 Sub-project 1（伪影 8 类 + 4 级程度）与 Sub-project 2（SNR/对比度）联合训练，输出 `eval_metrics.py` 基准报告（PR-AUC、$F_2$、Macro-F1、混淆矩阵）。


* **Phase 3：进阶对比实验（Track B & Track C）**
1. 若 5k 数据出现稀有类样本不足，启用 `src/synthetic_radon.py` 在绿灯数据上做物理伪影预训练。
2. 搭建 Track B（EmbeddingGemma 2 439M 对比学习 + MRL）与 Track C（VLM 视觉解冻 + CoT/Cloze），与 Track A 进行同测试集横向量化对比。


* **Phase 4：产出汇报材料**
1. 导出 Sub-project 1 & 2 的量化对比表、PR 曲线、混淆矩阵及 `report_filler.py` 生成的序列级完形填空报告样例。



## 9. Agent 执行禁令（Guardrails）

1. **严禁数据泄露**：划分训练/验证/测试集时，必须按 Patient/Series 级别切分，不可按单张 2D 切片随机打乱切分。
2. **严禁纯 MCQ 方式微调 VLM**：生成式 VLM 训练必须带视觉特征描述或 CoT 排查链。
3. **严禁冻结 Vision Tower / Projector**：微调 VLM 时必须解冻视觉侧参数。
4. **严禁红灯数据入库**：不得将带 `NC`（非商用）协议的数据集混入商业训练权重。
5. **严禁外传医疗影像**：若调用外部文本 API（如 DeepSeek），仅允许传入 Step 5 脱敏后的纯文本 JSON 摘要，严禁上传任何 CT 图像切片。
