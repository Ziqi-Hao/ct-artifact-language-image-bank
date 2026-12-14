# 常规 CT 伪影的手工 embedding

研究原型，适用于常规轴位单帧 HU 图像。输入一张切片，返回 15 维原始特征。提供独立参考库后，可以生成同协议校准向量、五组异常分数，也可以做余弦检索。没有训练神经网络。未经过临床验证，不能据此决定重扫或诊断。

## 先看实现思路

[Morris 实验记录](https://gist.github.com/jxmorris12/e46b73b75415f98a3e25c435a5d6f8d8)披露了三个定制的检索程序。ArguAna 使用语料内查询的预计算列，无法直接编码新问题，SciFact 和 NFCorpus 还使用重排。帖中 nDCG@10 不能外推为新患者的检测性能。这里借用的是针对领域构造特征、根据参考分布赋权、用独立样本验证的思路。[CDE](https://arxiv.org/abs/2410.02525)是另一个经过训练的上下文编码方法。

以下是原型自行设计的特征。链接指向方法依据或对照工作，未复现论文算法。

| 维度（从 0 起） | 观测量 | 容易混淆的情况 |
|---|---|---|
| 0–2 噪声 | 软组织高通残差 MAD × 1.4826，局部 RMS 的 25%、50% 分位。[CT 全局噪声研究](https://pubmed.ncbi.nlm.nih.gov/26102424/) | 重建核、剂量、层厚、正常纹理 |
| 3–5 条纹 | 90 个方向，沿 1 mm 宽线带聚合带通残差，对比两侧 2 mm 处的线带。取峰值、前三均值、峰值与背景尺度之比。[条纹统计研究](https://pubmed.ncbi.nlm.nih.gov/20036595/) | 骨缘、造影剂、肌间界面 |
| 6–8 环状 | 每个半径分 12 个扇区，对径向二阶差分取跨扇区中位数，再取上述三种统计量。[极坐标环伪影研究](https://pubmed.ncbi.nlm.nih.gov/28585520/) | 旋转中心偏移、正常环形组织、局部弧线 |
| 9–11 金属相关 | 只取穿过 >2000 HU 候选物的条纹线带，响应仍来自软组织。和有高密度物体的低伪影参考比较。[金属伪影量化研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC11302826/) | 极高密度骨或对比剂，饱和、弱金属、单纯暗带 |
| 12–14 运动相关 | 强边缘法线两侧 2–5 mm 的梯度扩展分位数与同向次峰。[运动伪影检测](https://pmc.ncbi.nlm.nih.gov/articles/PMC9371218/) | 正常双层结构、平滑、局部器官运动 |

对每一维做 log1p，再减参考中位数，除以 max(1.4826 × MAD, 0.05)。按可用高密度锚点分层。每组三维取中位数，负数截到 0。五组分数允许同时升高，最大值只用于异常排序。分数没有概率含义。余弦检索使用截断前的向量，以保留相对偏差方向。

## 运行

在本目录用 Python 3.13 运行。普通未压缩单帧 CT 可直接读取，压缩 DICOM 可能需要额外解码器。

~~~powershell
python -m pip install -r requirements.txt
python -m unittest -v
python benchmark.py
python embedding.py slice.dcm
python embedding.py slice.dcm --reference clean.npy
~~~

这台 Windows 主机也可用以下命令运行，无需依赖系统 python 别名。

~~~powershell
& "$HOME\.local\bin\uv.exe" run --python 3.13 --with-requirements requirements.txt python benchmark.py
~~~

~~~python
import numpy as np
from embedding import GROUPS, read_ct, encode, calibrate, embed, scores, retrieve

# clean_paths 由使用者准备。只用独立的同部位、同协议、人工复核的低伪影参考。
clean = np.stack([encode(*read_ct(p)) for p in clean_paths])
np.save("clean.npy", clean)
ref = calibrate(clean)
raw = encode(*read_ct("slice.dcm"))
z = embed(raw, ref)
print(dict(zip(GROUPS, scores(z))))

# gallery_paths 是独立病例库，至少五张，和查询、校准病例互斥。
gallery = np.stack([encode(*read_ct(p)) for p in gallery_paths])
indices, similarities = retrieve(z, embed(gallery, ref), k=5)
~~~

已有 HU 数组可直接调用 encode(hu, (dy_mm, dx_mm), center=(row, col))。像素间距支持 0.2–1.5 mm。默认旋转中心为数组中心，裁剪或偏心重建要提供真实坐标。请先确认 HU 单位、轴位和重建参数。不能使用窗宽窗位渲染的 PNG。参考集每个用到的分层至少 10 张，这是运行下限，不代表统计上充分。不要用同一患者多张相邻切片充当独立病例。

软组织或有效半径不足会报错，不能把报错当作阴性。无可测高密度条纹时金属三维填零，强边缘不足时运动三维填零，均不代表排除该类问题。单层不能稳定判断跨层错位、心肺运动或具体成因。噪声是质量维度，条纹和环是形态，金属与运动只是成因线索。未独立检测所有 CT 物理机制。

## 模拟实验结果

运行 benchmark.py。解析椭圆投影、240 角度平行束、Hann 滤波反投影。五种扰动依次为额外投影噪声、孤立坏射线、固定探测通道偏置、金属路径非线性低估、一次 1.5–6 mm 平面内突移。两种基线分别为普通图和含相同高密度物的线性重建图。两者都包含基础噪声。

随机种子 0–31 用于参考，32–43 构成 60 张有扰动的检索库，100–111 用于开发调试，最终测试 2000–2039。每个测试体模生成 7 张，共 280 张相关图像，独立体模数只有 40。

| 目标 | 对匹配基线 AUROC | 对其余六种版本 AUROC | 配对分数升高 |
|---|---:|---:|---:|
| 噪声 | 0.993 | 0.979 | 40/40 |
| 条纹 | 0.985 | 0.746 | 40/40 |
| 环状 | 0.900 | 0.901 | 37/40 |
| 金属相关 | 0.871 | 0.916 | 32/40 |
| 运动相关 | 1.000 | 1.000 | 40/40 |

五类扰动合并对两类基线的 AUROC 为 **0.918**。同样分层校准的单一噪声 MAD 为 0.676，未校准 MAD 为 0.439，直接取原始特征最大值为 0.644。余弦检索同扰动 Top-1 原始向量 179/200，校准向量 185/200。未做显著性检验。

条纹可能同时出现在运动和金属样本中，按注入机制互斥计分会压低条纹对其余类的区分度。金属只在金属扰动及其匹配基线中出现，有扰动检索库里高密度物体会提示类别。运动只模拟了整幅突移。以上结果检验代码和几何假设，不能推断临床准确率或优于现有模型。pydicom 随包 CT_small.dcm 只用于读图测试。

## 下一轮真实数据验证

1. 首选 [AAPM CT-MAR 数据说明](https://github.com/xcist/example/blob/main/AAPM_datachallenge/readme.md)。14,000 组混合模拟训练数据有配对图、投影及金属掩膜。比较相同植入物条件下伪影变化，单列有植入物且低伪影的阴性样本。其官方任务是校正，转检测需另定严重度标注。
2. [LDCT 质量评估工作](https://pubmed.ncbi.nlm.nih.gov/39265362/)可研究质量分数相关性，不能直接当五类伪影真值。真实运动和环状伪影需要另收集标注。可对照[多伪影 ViT 分类与定位工作](https://pubmed.ncbi.nlm.nih.gov/41917243/)，必须同一测试集比较。
3. 按患者分开发、校准、检索库和测试，整台扫描仪或外院留出。双人分级、允许多标签。固定阈值后报告每类 AUPRC、指定灵敏度下每检查误报数、拒测率、患者级 bootstrap 区间和跨患者检索 Recall@K。单独测试锐利核、骨骼、植入物、造影剂和偏心重建。真实图上先查看最高分误报，再只用开发集修改规则。
