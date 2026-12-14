# 可解释CT embedding V2（实验版）

校准输出携带`reference_id`（校准参数指纹）；检索排除不同指纹的向量，避免同模型、不同尺度的向量混排。这个指纹不替代参考库患者来源清单。

新入口：[embedding_v2.py](embedding_v2.py)。原 [embedding.py](embedding.py) 是冻结V1，历史脚本继续使用它。V2没有神经网络权重，不是已验证的临床模型。

## 当前默认行为

仍输出五组、每组三维，但返回 `Encoding` 而不是裸数组。默认 `Config(metal_descriptor='legacy')`：噪声、条纹、环、金属线带保留V1数值定义；某组失败不会抹掉其他组。运动测量排除高置信度候选金属5mm内的边缘，并限制在body区域；它仍只是边缘展宽/回声线索。

缺失组三维是NaN，`valid`五个标志说明可用组，`reasons`给出原因。JSON用null，不用非法NaN或正常零值。原V1在无锚点/无边缘时返回的零，在V2对应明确不可用。

**不要直接把NaN补零再余弦检索。不要把`valid.any()`当完整15维有效。**完整性用`valid.all()`，分组可用性逐项检查；不完整向量可以在预定公共组内检索。

## 最小使用

```python
from embedding import read_ct
from embedding_v2 import encode, calibrate, embed, scores, retrieve, Config

hu, spacing = read_ct('slice.dcm')
raw = encode(hu, spacing, protocol='abdomen_standard_1mm')
print(raw.to_dict())

# 已有HU数组直接传encode；原始RAW切勿当DICOM读取。
# ref_paths/ref_patient_ids需来自独立、人工复核、同协议低伪影参考库。
refs = [encode(*read_ct(p), protocol='abdomen_standard_1mm') for p in ref_paths]
reference = calibrate(refs, patient_ids=ref_patient_ids)
z = embed(raw, reference)
print(scores(z))  # 不可用组为None，分数不是概率

# gallery与query患者必须互斥；患者ID须已经合并同投影/重复检查关系。
gallery = [embed(encode(*read_ct(p), protocol='abdomen_standard_1mm'), reference)
           for p in gallery_paths]
hits = retrieve(z, gallery, query_patient_id=query_id,
                gallery_patient_ids=gallery_ids, k=5,
                groups=['noise', 'streak', 'metal'], min_groups=3)
print(hits)  # indices、similarities、实际公共组和被排除原因
```

示例中的患者分组、参考与图库不是代码自动提供的数据；不得拿同一图复制10次凑参考。

校准每个“protocol × 候选状态 × mask来源 × 模型配置”层独立进行。每组至少10个不同患者；同患者多切片先在log特征空间取中位数，再患者等权估计中位数/MAD。10是运行下限，不是充分样本量。模型无法核实提供的ID是否真实，应在数据manifest完成来源联结。`protocol='unspecified'`允许原始探索，禁止用于校准。

传入无匹配参考的查询时，该组不可用，原因是`missing_matched_reference_group`，不会偷偷用测试集拟合。不同模型配置、mask来源和协议不能共用参考库。

检索为整次调用选择固定共同组，不按query–candidate每一对改变维度。可以显式指定组，此时剔除缺组候选并记录原因；默认取全部兼容候选与query的共同有效组。默认至少三组，一个患者最多一条；相同患者、来源不匹配、零范数等均有明确处理。不同调用若使用不同组，其余弦分数不可直接比较。未做置信度或距离概率校准。

## 候选金属、环中心与模式

- 默认金属线带沿用 `>2000 HU` 锚点，以保留原模型对低HU高密度物的行为；它不是确认的植入物分割，骨/牙/亮条纹混淆仍未解决。metadata同时记录这个锚点数和较严格候选的面积，二者不能混同。
- 较严格的候选mask用>4500 HU种子、连通>2500 HU区域、面积≥1mm²；用于运动排除与可选context模式。该方法在本轮12个低HU模拟植入物上全部漏掉，因此不能当通用分割器。
- `center=None`默认图像中心，但标记`center_assumed=True`。裁剪或偏心扫描必须提供有依据的`(row,col)`；不应为了提高环分数在查询上搜索中心。
- `metal_mask=`允许显式传bool数组，必须与HU图同坐标，输出标记external。官方真值mask只适合单列诊断，不能混入“仅图像推理”主结果。

可选实验模式：

```python
candidate = encode(hu, spacing, protocol='abdomen_standard_1mm',
                   config=Config(metal_descriptor='context'))
print(candidate.to_dict())
```

这个模式将金属三维换成 `metal_context_rms`、`metal_bright_q95`、`metal_dark_q95`（均为HU）。它在3–60mm邻域上计算1mm/8mm归一化高斯差，排除金属与2mm边缘。**本轮对照未支持将其提升为默认模型**：共同病例的端点/单调性较弱，而且漏检低HU植入物。源码保留用于复现，不能与默认模型的校准/图库混用。请用`to_dict()`读取模式对应的特征名；全局`NAMES`是默认模式的名字。

## 命令行与测试

```powershell
# 在ct_artifact目录；使用已有uv（或安装requirements到独立环境）
& "$env:USERPROFILE\.local\bin\uv.exe" run --python 3.13 --with-requirements requirements.txt python embedding_v2.py slice.dcm --protocol abdomen_standard_1mm
& "$env:USERPROFILE\.local\bin\uv.exe" run --python 3.13 --with-requirements requirements.txt python -m unittest -v test_embedding test_embedding_v2
```

CLI只输出原始描述符与可用性，未经参考库校准不输出异常概率或检索结果。研究记录在 [第三阶段目录](../phase3_model_review_2026-12-08/)。旧参考 `.npy` 不兼容V2结构化参考，也不能跳过协议、患者身份与缺失组检查。
