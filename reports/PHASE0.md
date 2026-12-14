# CT QC · Phase 0 审计

2026-12-13，Toronto。当前工作区未找到交接所述私有切片、配套标注或 23 条语料。默认输入目录 `data/raw` 不存在。可审计私有切片数为 0，私有数据集实际规模未知。未划分数据、训练或上传影像。

## 数据核查

工作区原有文件中未发现 DICOM、NPY、JPEG 或候选无扩展名切片。原交接 ZIP 的目录仅含代码、文档和依赖说明。历史实验的 11 张 PNG 是图表、拼图及核验图，12 份 CSV 是实验记录。研究目录的 3 个 RAW 包括重建、投影和评分提交文件，另有 4 个 PKL。依据交接禁令排除 AAPM CT-MAR，未反序列化这些 PKL。详见 [历史审计](../phase1_research_2026-12-08/DATA_AUDIT.md)。

| 核查项 | 结果 |
|---|---|
| 私有切片格式、HU 范围、金属高值保留 | 无输入，无法评估 |
| 8 类伪影、4 级严重度、3 个四级质量维度和二分类可接受度 | 无标签，分布未知 |
| 患者和序列覆盖率、切片顺序、3D 完整性、跨集泄漏 | 无法核验 |
| 业务类别定义及 23→8 映射 | 尚无原始语料及业务标签字典 |

## 环境实测

NVIDIA GeForce RTX 2060，6144 MiB，采样时空闲 3680 MiB，驱动 551.61。uv 管理的 CPython 3.13.18 可用。系统 py 启动器仍指向缺失的 C:\Python313\python.exe。

| 导入项 | 版本 |
|---|---|
| torch | 2.7.1+cpu，CUDA 不可用 |
| timm / transformers / peft | 1.0.15 / 4.52.4 / 0.15.2 |
| scikit-image / nibabel | 0.25.2 / 5.3.2 |
| NumPy / Pillow | 2.2.5 / 11.2.1 |
| pydicom | 基础环境缺失，从离线缓存安装 3.0.2 至项目 .audit-deps |

## 复跑方法

在项目根目录运行。外置数据可追加 `--raw` 和 `--labels` 指向私有目录和 CSV。仅在确认 NPY 单位时追加 `--npy-hu`。

```powershell
$py = "$HOME\AppData\Roaming\uv\python\cpython-3.13-windows-x86_64-none\python.exe"
& $py src/test_audit_data.py -v
& $py src/audit_data.py --out reports/phase0.json
```

暂按 UTF-8 CSV 每切片一行，默认路径为 `data/raw/labels.csv`。示例表头如下，实际字段和编码待收到标注后核对。

```csv
path,patient_id,series_id,instance_number,split,artifact,severity,snr_1,snr_2,snr_3,snr_acceptable,contrast_acceptable
```

path 相对于输入目录。标签按原值计数，多标签组合暂按整格统计。常规单帧 CT 读取 DICOM 标识与线性变换，存储值和 HU 分开统计。仅对已给出的 split 检查跨集重复，空结果代表未检查。序号断档只是初筛，重建前还需验证切片空间位置、方向、层距与序列覆盖。优先按患者划分，缺失患者标识时须核实序列标识并说明跨患者独立性限制。

3 个临时构造数据测试通过，覆盖缺失目录、无扩展名 DICOM、3176 HU 极值保留、PNG/NPY、标签计数、序号断档和跨集重复。测试结果不代表模型效果。
