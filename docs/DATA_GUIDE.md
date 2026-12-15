# CT 图文库数据字典与复核流程

2026-12-15 · 公开仓库与本地全量采集包分开管理。原始文本、旧试点、新图文候选保持各自的编号和用途。

## 从哪里开始

1. 浏览器打开 `bank/gallery.html`。默认展示 13 幅伪影与对照整图。公开影像还包括其他 CT 28 幅、待配文 3 幅、辅助资料 42 幅。选择“全部索引”可回查 421 条登记信息。
2. 在 `bank/CT_QC_ledger.xlsx` 的“图文样本”核实面板、成像条件和具体表述，点击整图索引查看图注。“取图范围”同时列出本地原资料包、公开仓库和仍缺图的数量。
3. 图像预览按行锚定，含图的工作表请保持原顺序。筛选或检索请使用离线图库。复核意见填在黄色列并另存版本。

## 文件和字段

JSONL 文件使用 UTF-8 编码，一行对应一个对象。除非另有标明，文件路径以当前资料包或仓库的 `bank/` 为根。PSV 底稿用竖线分栏，不含表头，行号从 1 开始。

| 文件或字段 | 解释 |
|---|---|
| `audit/scope.jsonl` | 155 项来源。`archive_local` 是本地有图数，`public` 是仓库内图数，`local_only` 是仅保存在本地的图数，`missing` 是尚未取得图片的记录数 |
| `audit/documents.jsonl` | 128 个原件的版本、下载地址、页数和哈希。公开仓库应使用 `public_file`，历史快照位置为 `archive_path` |
| `audit/figures.jsonl` | 图件 ID、源文件、原图号、图注位置、存储路径、像素尺寸及版本等。以 `lab` 为原图号。F 编码为登记顺序，P 为单列预印本 |
| `path` 和 `file` | 图件表的 `path` 指图片，`file` 是采集时的原文路径，`published_source` 是当前可查的原文。图文样本表的 `file` 则指当前可查看的配图。空值代表文件未随此版本提供 |
| `caption`、`displaycap`、`caption_hash` | 图注或定位片段、显示文本、原始提取文本的 SHA-256。哈希使用规范化后的提取文本，不能用截短后的显示片段反算。图注以原文件为准 |
| `audit/pairs.jsonl` | 140 条候选。V001–V045 沿用首批编号，V046–V140 覆盖余下 95 个目标图号 |
| `audit/ct_focus.jsonl` | 25 条伪影与对照候选。按 `input_files` 顺序提供参照图与目标图。单文件可能是拼图，务必按 `where` 读面板 |
| `collection` | 整图的用途分组。“归档索引”保留出处和原始哈希，图片不随仓库发布，也不计入待配文影像。未随仓库发布的已配文图可无此字段 |
| `figure`、`where`、`scope` | 父图、面板或图组、子图提取或整图定位。只有 R008 的 12 张面板单独提取。需要对照其他面板的说明须回看整图 |
| `zh`、`en`、`state`、`condition` | 项目编写的双语描述、研究内状态和成像条件。状态不是统一临床量表 |
| `modality_scope`、`purpose`、`review_note` | 图像类别、建议任务和核查边界。124 幅中有 54 幅 CT 示例、49 幅体模或模拟、10 幅定位像或装置及热图、10 幅图组或带标注结果、1 幅实测重建示例 |
| `draft_line` | 项目底稿位置，按仓库根目录解析。`work_ledger/pairs.psv` 为首批，`pipeline/extra.psv` 为新增 |
| `sha256`、`figure_sha256` | 当前候选所指图片和父图的完整字节哈希。仅索引时仍保留采集快照哈希 |
| `audit/excerpts.jsonl` | 156 个摘录位置。原文、项目理解和证据边界分开。原摘录可作为主题证据，不自动证明后续全文或图中每个描述 |
| `audit/pilot_links.jsonl` | 24 条早期试点的图像相关性审计，`direct_image` 均为空 |
| `../provenance/lineage.jsonl` | 旧版文本依赖。仅有原型主题引用和后补参考，未建立已核验的逐句文献引文 |

## 数据生产

初次取图登记中，未配文整图有 258 幅。经 AI 按缩略图和图注筛选，R097-F03、R100-F01 和 R128-F02 进入本轮待配文清单。其余 255 幅按历史采集类别保留索引。原始文献、历史版本及配文编号保持可追溯。项目的筛选规则见 `pipeline/curate.py`。

运行 `python pipeline/pack_focus.py` 可离线重建 `experiments/CT_artifact_focus.zip`。精简包保留原图与独立子图，并在 `pairs.jsonl` 加入审阅坐标 `windows_xyxy_px`。坐标从原图左上角量起，右下边界不含。V019 只对应上排，V020 只对应下排，不能把两个结论都贴在整幅图上。网页只限定显示窗口，没有改动像素。

按来源号和版本核实题名、DOI 及图号。XML 优先使用图节点和原始图片；PDF 记录印刷面板在页面中的位置，坐标单位为点，原点在左上角。R008 保留整图和 A–D 子图。原文图件、版面提取和缩略图分别存储，不做伪影增删。

编写时先确定图或面板、观察目标、条件、可见现象与用途，再对照中英文含义。只有研究给出相同目标、配对设置和足够视野时才比较变化。未提及、不可判断和明确阴性需要分开记录。设备、剂量、窗设置等同时变化时不能把差异单独归因于一种方法。作者报告的分数仅在原研究量表内使用。

质量复核至少检查面板字母、原文来源、是否混合真实与模拟图、双语否定范围、是否存在无证据扩写，以及材料能否用于预期任务。出现问题时保留原编号，登记旧值、新值、理由、日期和复核人。本次没有医生复核结论，所有候选均未批准训练。复核 Excel 的状态不会自动修改 JSONL。

按来源分组可减少面板泄漏，仍需检查跨论文重复发表、共享数据集和同患者图。保留原始论文分组、方法和标注覆盖层，避免用图号、水印或热图颜色替代伪影信息。

## 恢复外部原件

以下命令从仓库根目录运行。默认不读取账号、Cookie 或用户凭据。下载器只请求清单中的公开 HTTPS 地址，逐文件核对 SHA-256。地址失效、版本改变或需要授权时记录失败，已有文件不同则拒绝覆盖。

```bash
python -m pip install beautifulsoup4 PyMuPDF==1.27.2
python pipeline/fetch_sources.py R047 R050 --figures
python pipeline/fetch_sources.py --all --figures
```

指定来源适合按需恢复。第二条下载命令尝试恢复已取得的原文及有校验值的配图，跳过仅存归档索引的图表和示意图，无法取得 76 篇缺失全文和 39 个缺失图件。未随仓库发布的文件写入 Git 忽略的 `local_sources/`，下载后不会自动变更公开台账或训练资格。复现 PDF 图区受渲染器版本影响，如哈希不同请直接回查原文和坐标。

早期 AAPM 模拟与消融研究单独管理。运行 `python pipeline/fetch_sources.py --aapm` 可从 [固定上游版本](https://github.com/xcist/example/tree/4993e87360912277d6c6f2235b91031b85f363f1) 恢复评分对象并核验哈希。该命令不会加载 pickle。仅在核实来源和使用条件后，在受控环境中运行相关研究代码。Box 样本、原始页面及包含本机路径的日志没有公开复制，见 [历史数据审计](../phase1_research_2026-12-08/DATA_AUDIT.md)。诊断统计、趋势表和去路径的日志另存于对应实验目录。

## 校验和更新

```bash
python pipeline/verify.py
python pipeline/fetch_sources.py --offline --public --figures
```

第一条命令检查文件哈希、工作簿公式和跳转、嵌图行、样本编号与底稿、试点隔离及原有文本的历史哈希。第二条检查已发布的论文和父图字节。两项都不需要网络。验证通过只说明记录与文件一致，不等于医学解读正确。

公开副本可用标准库导出样本表 `python pipeline/export_pairs.py`。原始采集者另有只读首版归档 `outputs/CT_QC_visual`，可执行 `python pipeline/build.py` 重新生成公开目录。该归档不随 Git 克隆。图文筛选依据保存在 `pipeline/build.py`。历史 `work_ledger/` 工具需采集缓存；不需要运行历史采集器就能读取仓库或执行校验。

需要重新生成图库和工作簿时，运行 `python -m pip install Pillow` 及 `python pipeline/release_views.py`，在具备 `@oai/artifact-tool` 的 Node 环境中运行 `node work_ledger/publish_github.mjs`。工作簿输出至 `work_ledger/figwork/github/CT_QC_ledger.xlsx`。检查后再复制至 `bank/` 并重新核验。若修改条数，须同步更新工作簿公式范围、统计断言与说明。

## 发布范围

公开仓库优先选用文献自身明确标识 CC BY 4.0 的版本及 [ACL 2016 年后自有出版物](https://aclanthology.org/faq/copyright/)，保留作者、网址及许可链接。对另列第三方图片来源、非商业或禁止演绎条件、来源权限未明的原件，本次采用索引交付。不同许可条件分开保留，不对第三方图文另行授予许可。详见 [署名清单](../bank/ATTRIBUTION.md)。
