# BIOSTAT 625 项目复核记录

复核对象：课程 final project 两页要求、仓库中的一页 proposal、Aayush 提供的 Word 原稿、修订分析代码和输出，以及 PR #1。课程标准是这次提供的 final project.pdf，而非此前记忆中的 Synthea 计划。

## 判断

项目方向与课程和当前 proposal 一致：真实公开临床数据、LOS 问题、自己实现的 L1 Poisson 算法、数值核验与计算效率比较。当前修订有实质内容。不能因模型没有优于中位数预测就判定项目失败；应如实报告这一结果。不能保证评分或声称完成了真正前瞻验证。

前一版报告改变原稿结构过多。现版本直接编辑所提供的 Word，保留标题、六个编号章节、原引言和 cohort 段落；更新必要的方法、结果、解释和图表。另提供 Word 修订痕迹，便于逐项接受/拒绝。R Markdown 生成同内容的提交 PDF；Word 是协作编辑副本。

## 课程要求对照

| 要求 | 本次处理与证据 | 判断 |
|---|---|---|
| 真实、公开、大型数据及明确问题 | UCI 101,766 encounters、71,518 patients；比较 admission-oriented 与 full-encounter LOS 预测 | 符合方向；不将其夸为超大规模数据 |
| 有意义的计算挑战 | 非线性 Poisson 曲率、非光滑 L1、稀疏运算、回溯与 KKT 检查；108 个分组 CV 拟合 | 有明确计算贡献；不能声称方法必须更快 |
| 正确、清楚、可复现代码 | 数据下载与校验、分组划分、fold 内预处理、独立 alpha 搜索、环境版本与 CSV | 已核验数值和保存输出；下载器的本地校验路径已运行，新网络下载仍取决于用户网络 |
| 报告完整 | 保留 abstract、introduction、methods、results、discussion/conclusion、references、两人贡献和简短 ChatGPT disclosure | 内容完整 |
| R Markdown → PDF；总长不超过 5 页 | final_report.Rmd → final_report.pdf；最终页数见 document_qa.json | 按该 PDF 提交，勿把 Word 当作规定的提交格式 |
| 公开 GitHub 协作链接 | fork 分支与 upstream PR #1；合并前 Aayush main 不变 | 常规协作方式；无需重写上游历史 |
| 仓库不含大体积原始数据 | 提交分支排除继承的约 18 MB CSV；下载器保存到忽略目录并验证 SHA256 | 只从当前文件树排除，旧 Git 历史仍保留；没有清理历史 |
| 图形 | ggplot2：MAE 与区间、运行时间；补充目录含 LOS、误差、收敛与重要性 | 正文集中两张图，其余作补充 |
| AI 工具及用途、核验；保留完整历史 | 用户确认均为 ChatGPT；正文简短披露；prompt/output 保留至成绩公布、按要求提供 | 不必现在附 prompt；仍由作者实际保留记录 |
| 合理范围和深度 | 重点落实原 proposal 的计算算法、验证、timing、信息时点 | 有实质工作；不保证教师对范围的具体评分 |

## 按优先度审查修改

| 优先度 | 问题及决定 |
|---|---|
| 必须 | 出院去向不能放入入院预测；诊断记录时点不明确，单独列 sensitivity；administrative fields 也不能保证即时可用 |
| 必须 | 预处理须在每个 CV training fold 拟合；按 patient 分组；L1/L2 分别选择惩罚；类别 ID 不当连续数值 |
| 必须 | 优化迭代结束不等于收敛；增加 KKT、回溯、独立 SciPy 数值对照，并复用原实现的基础函数 |
| 必须 | MAE 应与训练集中位数基线对照；当前 admission 模型均未改善该基线，不能写“成功提升预测” |
| 必须 | 1–14 天为来源纳入范围；没有证据证明 capped、top-coded 或 right-censored；不能以 0.55 天差值量化因果 leakage |
| 必须 | 不能声称显著稀疏或算法比等价实现快：admission L1 有 135/136 非零系数；L1 与 package L2 的目标、solver 和 tolerance 不相同 |
| 必须 | 保留原稿结构、简短而真实的 AI 说明、5 页 Rmd PDF、大数据排除与下载说明 |
| 建议且已完成 | paired patient bootstrap、诊断 sensitivity、3 次重复/5 个样本量 timing、RF 原始变量 permutation importance；timing 现排除矩阵取行 |
| 可选并不继续扩张 | XGBoost、LOS≥7 分类、新数据外部验证。课程未强制这些方法；proposal 中 XGBoost 与 coefficient-level importance 未完整落实，已有 RF importance 回答特征问题，数值验证和 scaling 为当前重点 |

删除 weight、使用 diagnosis chapter 代替 raw-code dummy、缩放数值变量是有说明的建模选择，不能全部称为原代码错误。多项选择同时变化，旧新误差差异无法归因于一个修复。原 RF 架构保持固定，非全面调参比较。

## 数值与实际限制

- Admission RF MAE 2.247762；median baseline 2.235470；custom L1 2.244834 天。四舍五入后相似，全文解释以未舍入结果为准。
- Full-encounter RF MAE 1.694200 天；paired MAE 差 0.553562 天，95% patient-cluster bootstrap 区间 0.533992–0.574181。区间只考虑固定模型下的测试患者抽样。
- 15 行模型结果已由本地保留预测重新计算；108 行 CV 与最终 custom fit 的 KKT 满足阈值；独立数值检查通过。不是对所有可能数据的正确性证明。
- 保留原 patient holdout 便于对照，但这个 test set 已被之前分析看过，因此属于方法重分析，不能声称从未触碰的最终验证。
- 28 个原有非原始数据文件保持逐字节一致。原始代码、config、报告模板、slides、website 不覆盖；这些旧入口仍显示旧结果。修订结果统一从 lizi_revision/README.md 进入。
- 当前 Poisson 作为正条件均值模型使用；LOS 有界且过度离散，不作正确 Poisson 分布或系数推断的声明。

## 提交和沟通

提交 final_report.pdf 及公开的修订分支链接；保留 Rmd、代码、图表数据和日志。Word redline 发给队友用于审阅。原稿副本保留；不将红线版当最终提交件。邮件草稿明确说明延续原工作、必要修复与结果解释变化，尚未发送。提交前两位作者仍需读懂方法、核实贡献，并实际保留 AI 历史。
