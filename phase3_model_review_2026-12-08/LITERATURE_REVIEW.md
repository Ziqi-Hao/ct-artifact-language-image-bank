# CT伪影embedding：检索与设计审阅

**最终决策说明：**下文涉及高置信度金属掩膜、多尺度邻域残差的内容是初始候选的设计依据。实际对照未支持其替换旧金属特征；最终2.1默认保留旧金属定义，仅把context作为显式实验选项。具体结果见RESULTS.md和DECISIONS.md。

检索日期2026-12-08；围绕金属量化、噪声、环、运动、无参考IQA、特征可重复性和学习型替代路线开展定向扩展检索。以下是本轮实际核对到的代表性证据，不是PRISMA系统综述，也不主张穷尽文献。优先论文、作者/官方代码文档；部分PMC/PubMed页面触发浏览器检查后改用出版社公开页面。摘要可见不等于已读全文。

## 证据到实现的映射

| 来源 | 核对范围与关键点 | 对本项目的决定 |
|---|---|---|
| [Cammin等，A robust index for metal artifact quantification，2024](https://doi.org/10.1002/acm2.14453) | 公开全文§2.1–2.4、Discussion；rho-index从定向剖面极值及背景ROI进行噪声补偿，需人工定义区域 | 不把原来的“峰值/背景MAD”叫rho-index。没有可靠无伪影背景ROI时，不直接移植其噪声扣除公式；金属内像素不参与新邻域统计 |
| [Große Hokamp等，Quantification of metal artifacts: methodological considerations，2020](https://qims.amegroups.org/article/view/41382/html) | 公开全文；比较多种量化方式，强调区域选择、评价方法与视觉判读的关系 | 报告ROI面积和来源；既比较端点也看阶梯，不以单一统计量代替读者标注 |
| [CT MAR algorithms: Toward a framework for objective performance assessment，2020](https://doi.org/10.1002/mp.14231) | 公开摘要/出版社可索引段落；区分读者、物理量和任务型评价 | 描述符响应提升不等于病变可见性提升；本轮不引入“诊断准确率”结论 |
| [Christianson等，Automated Technique to Measure Noise in Clinical CT Examinations，2015](https://doi.org/10.2214/AJR.14.13613) | 可公开摘要及后续方法比较；自动全局噪声测量需要组织/窗口约定 | 当前MAD是高频残差代理，不冒充已复现Duke GN；保留定义以隔离本轮金属改动 |
| [Weaver等，A comparative evaluation of CT global noise calculation methods，2025](https://doi.org/10.1002/acm2.70288) | 出版社公开摘要与Methods；不同GN算法、组织选择与核会产生明显差异；Wisconsin路线用邻层差分 | 单层合同不扩展为隐式邻层算法；强制显式协议校准，不声称一种噪声量跨核通用 |
| [Comparison of ring artifact correction methods for flat-detector CT，2009](https://doi.org/10.1088/0031-9155/54/12/018) | 摘要；极坐标表达与中心相关 | 没有依据通过放松扇区覆盖来“救回”环特征；保留物理中心假设，环缺失显式标记 |
| [TomoPy官方corr API](https://tomopy.readthedocs.io/en/latest/api/tomopy.misc.corr.html) | `remove_ring`接口的center_x/center_y与阈值参数 | 这是校正接口而非本任务的severity embedding；不直接调用去环函数做分数，更不能把自动中心猜测当真值 |
| [Liu等，Graph-Based Motion Artifacts Detection Method from Head CT，2022](https://www.mdpi.com/1424-8220/22/15/5666) | 公开全文/摘要；头部专门模型与图结构路线 | 原边缘展宽只是运动线索，不是该论文复现；本轮去除候选金属附近边缘，弱支持报缺失，不外推心肺运动 |
| [IBSI标准化特征研究，2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7193906/)及[官方IBSI](https://theibsi.github.io/) | 标准定义、处理配置、参考数据和软件验证框架 | 保存mm尺度、参数、来源与哈希；自定义特征不称IBSI认证。不同维度版本不得混用旧参考向量 |
| [IBSI卷积滤波标准化，2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC10902595/) | 可公开摘要；滤波器定义与输出参考图支持重现 | V2明确高斯物理尺度、归一化边界与强度裁剪；不按图像像素固定sigma |
| [Low-dose CT perceptual IQA，2024](https://www.sciencedirect.com/science/article/pii/S1361841524002688) | 可公开摘要/数据描述；1000张CT及读者总体质量评分 | 可作为后续独立总体IQA任务；它不提供五类形态/金属严重度真值。第三方PNG镜像未证实HU，不用于本轮训练 |
| [Meng等，多伪影ViT分类与定位，2026](https://pubmed.ncbi.nlm.nih.gov/41917243/) | 公开摘要与声明；提出多伪影分类定位框架 | 作为未来监督模型对照方向；本轮未取得可复现权重/匹配标签，不直接用其论文指标宣称比V1/V2好或差 |
| [Haneda等，AAPM CT-MAR Challenge，2025](https://doi.org/10.1002/mp.70050)与[公开工具](https://github.com/xcist/example/tree/main/AAPM_datachallenge) | 第一阶段已核对生成、图像格式、mask与评分；当前29例已全部接触 | 只用于开发回归；需要母患者映射、新轻伪影植入物与独立读片后才谈未见患者效果 |

本轮没有找到足以直接替换当前模型且同时满足“单层HU、五类可解释、患者外测、公开匹配权重与标签”的现成实现。这里的“没有找到”是本轮检索结果，不是不存在的证明。不因论文报告很高准确率就跳过数据口径核查。

## 代码审阅结论（修改前）

1. **高优先级：环状组的失败传播到整个向量。** 已在前轮62个输入复现；软组织整体充足并不保证跨扇区覆盖。V2按组保留结果，缺失组为NaN+原因；不降低环的几何门槛。
2. **高优先级：缺乏支持与测得正常混淆。** 原金属/运动在支持不足时返回三零。V2明确无高置信度候选、无足够边缘等状态；校准及检索也必须识别缺失。
3. **高优先级：金属锚点不是金属分割。** >2000 HU包含骨/牙、亮伪影，且候选集合随强度改变。V2增加高阈值种子和低阈值连通扩展，降低一些骨锚点混淆；此改动会牺牲低HU植入物召回，不能隐瞒这一取舍。
4. **高优先级：原软组织门控会把严重伪影排出被测区域。** 新金属量使用候选物周围广义body范围，保留暗/亮异常的空间响应；噪声、普通条纹仍使用旧ROI，是有意保留的限制。
5. **中优先级：比值量的分母也被伪影影响。** 新金属三量直接保留HU幅值，不用同一污染区域的MAD再相除；代价是噪声、正常结构与核仍会影响它，必须独立参考校准。
6. **高优先级：缺失维度会让逐候选余弦空间不同。** V2每次检索固定公共组，显式报告参与组，少于三组拒绝；不按每对向量偷偷挑不同维度。
7. **中优先级：同患者多图、参考集不足和来源混用。** 检索显式传患者组ID并去重，校准必须记录协议/候选状态/mask来源/模型配置；参考库独立性仍需数据管理提供可信身份。

## 本轮为何选这一个候选

选用“可用性修复+候选金属周围的多尺度残差幅值”作为固定工程候选，没有在29例上搜索网络、阈值或特征组合。它容易逐项审计，能保留暗带与亮条纹的方向信息，并能单独检查金属内强度是否影响结果。但这些优势是设计动机；是否改善检测/检索必须依实际比较和后续独立数据决定。

没有直接实现rho-index：没有人工或可靠自动的纯背景ROI与条纹方向，公式看似可抄但前提不成立。没有换成通用视觉embedding：当前没有同患者分组的标注训练/验证集，且窗化图与HU描述符的输入语义不同。没有让环模块猜中心：在这些已见样本上调整中心可能只是对解剖过拟合。

后续应增加真正的纹理/深度编码器对照、明确的等预算人工特征设计对照，并在独立病例上比较，而不是将本轮文献启发的工程修改包装为“已证明LLM发现优越新特征”。
