# AAPM CT-MAR 第一阶段数据审计

审计日期：2026-12-08（America/Toronto）。范围：公开发布的数据定义、实际文件、对照与患者独立性；未修改编码器、未筛选新特征、未计算新的性能结果。

## 1. 决策

**可开展：公开评分样本的读取、金属外误差分析、重复解剖审计，以及明确标为合成的固定植入物反事实压力测试。需补证：在未见患者上比较伪影严重度与跨患者检索。当前不可开展：仅凭这批数据宣称真实植入物临床有效性，或宣称 LLM 新特征已优于冻结规则。**

最关键的证据如下。

1. 训练 `Target` 是无虚拟金属图，不是保留同一植入物的轻伪影图。输入与标签共享母解剖，不共享金属状态；不能把二者直接作为核心阳性/困难阴性。
2. 29 个评分场景同样基于临床图像加模拟植入物；不是 29 个独立真实植入物临床病例。实际评分字典包含 `01`–`30`，而评分循环只用 `01`–`29`。`30` 的用途未证实，隔离。
3. 在 01–29 中，参考图只有 **20 个逐字节不同的数组**；这不是 20 个独立患者的证明。发现重复组 `{06,07,08,09,10}`、`{16,17}`、`{19,20}`、`{21,25}`、`{22,26}`、`{28,29}`。按 CaseID 拆分会发生确定的解剖泄漏。
4. 公开小样本已下载并实查：Box 的 29 号重建与 `wmetal.pkl['29']` 完全一致，关联的 `base` 与金属掩膜可在数组坐标下对齐。没有实查到一对同植入物且经读片确认一轻一重的真实临床图。
5. 当前发布说明存在计数、FOV 和标签开放状态差异。下文保留冲突，不能用最方便的版本替代核实。

## 2. 本地交接与冻结基线

读取了原工作区 `ct_artifact/handoff/CT_artifact_handout.pdf` 全部两页及 `CT_artifact_research_report.pdf` 第 6–10 页，并核对 `README.md`、`embedding.py`、`benchmark.py`。采用原工作区只读路线；未将目录中历史 handoff ZIP 当作本次上传包解压。交接文本和页面总览在 `evidence/`。

输入合同：有限二维 HU，面内间距 `(dy, dx)` 各在 0.2–1.5 mm；常规单帧 DICOM 由 slope/intercept 转换，RAW 应直接调用 `encode(hu, spacing)`，不能交给 DICOM 读取函数。默认中心 `(shape-1)/2`；偏心或裁剪重建必须有中心依据。不能输入显示窗后的截图。

15 维按噪声、条纹、环、金属相关、运动相关各三维排列；金属锚点是图中 `HU>2000`，不等于真实金属分割。代码 `encode` 的 docstring 写“9 raw features”是过时文字，返回数组和 `NAMES` 均为 15 维，本轮保持原样。参考校准为 `log1p` 后中位数/MAD，尺度下限 0.05；按首个金属特征是否大于零分层，每个使用层至少 10 条参考（实现下限，不代表独立患者数充分）。五组分数取组内中位数并下截零；余弦检索使用保留正负号的完整校准向量。

软组织支持不足等会抛错；金属或强边缘支持不足可返回该组三个零，零不是确认阴性。报告必须区分整图拒测和某组缺少有效支持。

既有结果来自 40 个体模的 280 张相关重建；测试种子 2000–2039，参考 0–31，图库 32–43，交接报告记载开发 100–111。普通与含相同高密度物的线性重建是不同阴性。不能把体模结果当患者证据。本轮没有重新跑体模性能测试。

冻结 SHA-256（完整记录见 `evidence/baseline_hashes.json`）：

| 文件 | SHA-256 |
|---|---|
| embedding.py | dc85f80e13bcfff6f5743b7f27e267be396ae3ec643cbbc11082ad54cd08d316 |
| benchmark.py | 69892b78ed0b54549a39a6133cbe3ee74bb477f1fa54d009deefef56977005a4 |
| README.md | 770bf6bc72748add633ab2e0a6350e8c6f11791a8d3aba5cb72484962e82748f |

## 3. 来源与证据表

状态含义：**文档已证实**＝来源明确陈述；**样本已核实**＝本轮读取了对应字节/数组；**待样本核实/待补证**＝不可作为已建立事实。网址所指 main 可能变化，本轮副本、Git tree SHA 与下载哈希保存在 `evidence/`。

| 来源及定位 | 证据及边界 | 状态 |
|---|---|---|
| [官方起点](https://github.com/xcist/example/blob/main/AAPM_datachallenge/readme.md)，Background、Downloading 两节 | 14,000 训练场景、29 最终评分场景；5 个反馈场景不在当前包；提供 Box 下载、两篇 2025 论文及引用要求 | 文档已证实 |
| [Overview](https://github.com/xcist/example/blob/main/AAPM_datachallenge/Overview.md)，Training/validation datasets | label 无虚拟金属；最终 MAR 输出应保留金属。不能把“无金属”和“有金属但伪影轻”混同 | 文档已证实 |
| [生成说明](https://github.com/xcist/example/blob/main/AAPM_datachallenge/data_generation.md)，Clinical patient images、Metal objects、CT physics models | 临床解剖经频率增强，加随机形状金属，用 CatSim 模拟；材料包含 amalgam、stainless steel、copper、Cobalt、Titanium。模型包括能谱、噪声、散射等；不是原始临床采集的成对投影 | 文档已证实 |
| 同页 Metal objects | 256×256 是对象局部模板；另生成与重建同格点的 512×512 图像掩膜。不能把 256 模板直接覆盖重建 | 文档已证实；训练 mask 文件尚未读取 |
| [训练 Box](https://rpi.box.com/s/7p8tkqj5ewhtdad2h8kx975i9qg6b7a4)，README_training_data.txt，file ID 1385698559046 | 六种文件、little-endian float32 RAW、图像 HU、投影无量纲 post-log、金属 JSON 的 `mat_name`、训练 FOV | 说明原文已下载；训练六件套待样本核实 |
| [训练 info](https://rpi.box.com/s/7p8tkqj5ewhtdad2h8kx975i9qg6b7a4/folder/239030843875)，update_details.txt | 2023-12-09 修复 mask/info 编号；2025-07-16 标记 274 个大金属场景散射校正问题；附残留金属排除清单 | 四份文本已下载并计数 |
| [评分 Box](https://rpi.box.com/s/p8aayubdww9tav66urn9tvpsv2bwyxar)，README.txt，file ID 1522841431160 | 逐例 FOV、HU、小端 float32、同方向；要求输出金属高于逐例阈值。29 号 RAW/投影可公开下载 | 文档与 29 号字节均已核实 |
| [评分代码](https://github.com/xcist/example/blob/main/AAPM_datachallenge/scoring/score.py)，数据加载、cases、img_1、metal mask 段 | `base.pkl` 是无金属参考；01–29 为正式循环；03 号空心 mask 填洞用于评分；字典非 DICOM | 源码及四字典已核实 |
| [评分字典目录](https://github.com/xcist/example/tree/main/AAPM_datachallenge/scoring/1_data_dicts) | base/wmetal/structures/parameters 实际公开；均有 30 个键。Overview 仍写 labels 不公开，反映文档与当前包不同 | 样本已核实，优先记录当前字节事实 |
| [投影重建说明](https://github.com/xcist/example/blob/main/AAPM_datachallenge/proj_and_recon/readme.md)、[AAPMRecon.py](https://github.com/xcist/example/blob/main/AAPM_datachallenge/proj_and_recon/AAPMRecon.py) | 读投影 `[1000,1,900]`；输出 HU；`recon.mu=0.02`、`huOffset=-1000`；提供 head/body 或数值 FOV | 文档/代码已证实，未重建验证 |
| [Haneda 等挑战论文](https://doi.org/10.1002/mp.70050)，§2 数据生成/评分、§4 局限 | 训练母病例约 1,230 个 DeepLesion 患者和 10 个 UCLH 患者；评分由模拟器生成；还报告 1,000 张附加测试图，不能据此假定其已独立公开或与本研究患者互斥 | 文档已证实，母病例逐例映射待补证 |
| [Peters 等数据库论文](https://doi.org/10.1002/mp.70020)，Methods/Results 摘要 | 描述混合模拟数据库与体模物理验证；这类真实性验证不等同于 embedding 的真实患者外测 | 摘要已核实，未假称读过受限全文 |
| [GitHub LICENSE](https://github.com/xcist/example/blob/main/LICENSE) | 仓库 BSD-3-Clause；应保留署名/许可。不能自动推定覆盖外链全部影像与原始患者数据的再分发 | 许可文件已下载 |
| [UCLH Zenodo v4](https://zenodo.org/records/1215676)，Rights、Versions | CC BY 4.0；v4 NIfTI、v2 原始 DICOM。生成页另引旧记录 1199398；需落实本次 AAPM 实际所用版本 | 文档已证实 |
| [NIH DeepLesion 官方 Box](https://nihcc.app.box.com/v/DeepLesion) | 列表可见 readme.pdf、FAQ.pdf、DL_info.csv；本轮两份 PDF 下载返回 403。第三方镜像许可标签互相矛盾，不用其代替官方授权 | 原始许可条款待补证 |

AAPM 主页面有研究使用和致谢指引，但本轮取得的两份 Box README 均无独立影像许可段。可进行公开文件本地研究审计；公开再分发、扩大用途前需记录适用数据条款/管理方确认。本轮未联系管理方或发送邮件。

## 4. 文件定义、配对与数量

### 4.1 训练文件合同

训练 Box 根目录实际列出 `head1.tar.gz`、`head2.tar.gz`、`body1.tar.gz`–`body13.tar.gz`、README 和 info 目录。单包约 3.13–8.40 GB，完整包未下载，不能声称已经逐项核对 14,000 组。文件名规则来自已下载 README：

| 路径模式（以 head 为例） | 金属状态/用途 |
|---|---|
| `head{folder}/Target/train_head_nometal_img{n}_512x512x1.raw` | 无虚拟金属参考重建；原背景仍可能有残留小金属 |
| `head{folder}/Baseline/train_head_metalart_img{n}_512x512x1.raw` | 含虚拟金属与伪影重建 |
| `head{folder}/Target/train_head_nometal_sino{n}_900x1000.raw` | 无虚拟金属投影 |
| `head{folder}/Baseline/train_head_metalart_sino{n}_900x1000.raw` | 含虚拟金属投影 |
| `head{folder}/Mask/train_head_metalonlymask_img{n}_512x512x1.raw` | 图像坐标金属掩膜，README 统一称 RAW float32，实际取值待核实 |
| `head{folder}/Mask/train_head_metalinfo{n}.json` | `mat_name` 已有文档依据；其他字段、原始病例字段尚未读取 |

配对键应包含发布版本、head/body、folder、n；n 不连续，不能按文件排序 zip 配对。六件套共享同一场景索引；是否共享随机噪声 realization 未明确，不能声称共享同一实际采集投影。`n` 不是已验证患者 ID。

HU：发布图像已经是 HU，无需再次转换。若输入是模拟衰减系数 μ（mm⁻¹），公式 `HU=1000*(μ/0.02-1)`；不能将该公式施加于 post-log 投影。模拟 `phantom.vf` 则是密度图，亦不是直接 HU 输入。训练 body 间距 400/512=0.78125 mm，head 按下载 README 与重建代码为 220.16/512=0.43 mm；生成页写 22.16 cm（221.6 mm），有冲突，入库应记录采用来源并用实际重建配置确认。评分图必须用逐例 FOV，不套训练值。

### 4.2 数量分账（不相加为患者数）

| 类别 | 发布口径 | 本轮实查 | 可解释单位 |
|---|---|---|---|
| 合成训练配对 | 总数 14,000；Overview 为 head 1,773/body 12,227；Box README 为 head 1,626/body 12,374 | 列出 15 个压缩包；没有展开全量训练六件套 | 合成场景/切片，不是患者；分项冲突未解决 |
| 挑战正式评分 | 29（01–29） | 四字典均可读；29 组正式图像/掩膜存在；Box 29 号图像和投影实查 | 模拟金属场景；20 个不同 base 数组，独立患者数未知 |
| 字典附加项 | 30 号 | 1 个额外键 | 未知用途，不纳入正式 29 |
| 挑战反馈 | 5 | 当前包未含 | 不计入可用评分库 |
| 论文附加测试 | 1,000 图像 | 本轮未定位独立公开包及母病例表 | 不计入新增独立病例 |
| 独立真实临床植入物验证 | 当前发布链没有已确认队列 | **0 个本轮核实病例** | 不是断言世界上没有这类公开数据 |

训练 info 实查：残留小金属列表 body 428 行、head 25 行；大金属问题列表 274 行。列表可有重叠，不能直接从 14,000 连续相减；需在完整 manifest 上按键求并集。残留列表包含 `body1,5` 等场景键，不提供母患者身份。大物体异常有模拟器/散射校正特异性，主分析先隔离，另做压力测试。

### 4.3 共享关系与身份字段

评分 `parameters['01']={'bonetrs':1600,'voxelsize':[0.976562,0.976562,1.25],'beamangle':135}`。所查参数只有阈值、体素间距和束角；结构字典是 ROI/mask；没有 PatientID、StudyUID、SeriesUID 或原始 DeepLesion/UCLH 文件名。不能由相同 FOV 或相邻编号认定同患者，也不能由不同图像认定不同患者。

原始 DeepLesion 的患者/检查/序列/层身份可作为回溯候选，但必须获得 AAPM 场景到源文件的映射；UCLH 也需 subject/session 到场景的对应表。完整映射未证实时：精确哈希去重只能发现部分泄漏，解剖配准/相似度聚类也不能证明患者独立。核心跨患者研究暂停；可报告“跨场景探索”，不能换一个名称后仍声称跨患者泛化。

## 5. 实际样本核查

复现：使用含 NumPy 的 Python 运行 `python audit_samples.py`。脚本对 pickle 限制可加载的 NumPy 类型，没有执行上游评分代码。详细 30 条结果在 `evidence/sample_audit.json`，源字节大小/哈希在 `downloads.json`；所有文件均保留在本研究目录。

| 实查文件/对象 | 形状、类型、数值 | 配对/坐标结论 |
|---|---|---|
| Box `29.metalart.img_512x512x1.raw` | 1,048,576 bytes；`<f4` 按 C-order reshape 512×512；全有限；范围 −5884.8223 至 25650.8184 HU | 与 `wmetal['29']` 逐元素相等，最大差 0 |
| Box `29.metalart.sino_900x1000.raw` | 3,600,000 bytes；`<f4` reshape (1000,1,900)；全有限；−0.0193443 至 14.0833712 | 同 CaseID 的投影；无量纲 post-log 依据 README/读取代码；数值不能独立证明物理标定 |
| `base['29']` | float32，512×512；−1144.1748 至 1052.0952 HU | 无虚拟髋植入物参考；不是低伪影植入物对照 |
| `structures['29']['metal']` | bool，512×512；2,275 像素；零基、含端点包围框 row 190–244、col 158–358 | 同格点覆盖两侧髋部金属；mask 内 wmetal 中位数 10121.975 HU、base 中位数 213.731 HU |
| `parameters['29']` / Box README | 500 mm FOV，对应精确间距 0.9765625 mm；pkl 间距是截断小数 | 参数并非患者 ID；无 DICOM affine，不能声称已证明患者 LPS 坐标方向 |
| GitHub `submission/01.raw` | float32，512×512，范围 −1000 至 5000；既不等于 base01，也不等于 wmetal01 | 来源/算法未明，只能视为示例提交，不能作为独立临床或金标准 MAR 结果 |

29 号 mask 内超过 2000 HU 的比例原方向 96.57%，转置 0.088%、上下翻转 0%、左右翻转 67.82%。结合已查看的 `evidence/case29_overlay.png`，支持该样本的原始数组方向对齐；不能只凭形状相同判定全库正确。其他病例仍需逐例叠加检查。03 号评分代码会填补空心 mask；审计应同时保留原始 mask 与评分 mask，不能悄悄覆盖原文件。

评分 README 建议的金属回填值有些仅 351、801、1301、1851 HU，低于冻结编码器 2000 HU 锚点。**因此 MAR 输出即使保留金属，也可能因数值约定失去锚点；分数下降不能直接解释成伪影减少。** 应把金属数值约定列为单独敏感性试验，不修改冻结阈值来适配盲测。

## 6. 缺项、访问情况与最小补证

网页检索工具初次打不开两个 Box 链接；本机公开 HTTP 下载成功取得 README、info 与 29 号样本，故不能把 Box 标为“无权限”。训练压缩包较大，本轮未全下载；未核实训练 JSON 是否还有源病例字段，不能断言绝不存在。NIH 官方 FAQ/readme 下载为 HTTP 403；其许可细节未核实。Peters 论文仅核实可公开摘要。上述限制不会妨碍格式审计，但限制患者独立性、全量计数和使用权结论。

最小补证清单：

1. 获取带版本的场景→源数据集/母患者/检查/序列/层映射（评分亦需）；有意重复植入物场景和同投影不同重建必须可联结。管理方只需提供稳定脱敏组号，无需个人身份。
2. 从训练包取得至少一个完整六件套及完整 manifest，验证 mask 编号修复、JSON 字段、dtype、HU、坐标；对计数冲突按当前包重算。确认 30 号用途。
3. 建立保留相同植入物的低伪影版本：优先同原始投影的未校正/MAR 重建，记录算法、核和金属像素值，双读者确认低伪影；MAR 不是自动阴性。或以同几何/材料重新模拟理想和退化版本，但只支持合成结论。
4. 明确 Box 数据及其源图的适用许可、引用和再分发边界。保存条款快照。
5. 外部真实临床队列需同时有轻、重植入物病例及患者分组、HU/几何、读片标签；在这些条件下才能开展临床外测。

立即可执行的下一实验：用已经取得的 01–29 base/wmetal/mask 做**固定金属像素的反事实严重度阶梯**，详见 EVAL_PROTOCOL.md §2。它可检验分数是否只响应金属存在、尺度变化或重建纹理，但不能替代患者泛化实验。正式 LLM 特征研究在补证关卡通过前继续冻结。
