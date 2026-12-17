"""Create reviewer and email notes using the actual analysis outputs."""
import json
from pathlib import Path
import pandas as pd

HERE=Path(__file__).resolve().parent


def main():
    m=pd.read_csv(HERE/'outputs'/'model_metrics.csv')
    g=pd.read_csv(HERE/'outputs'/'paired_comparisons.csv')
    def mae(fs,model):
        return m[(m.feature_set==fs)&(m.model==model)].mae.iloc[0]
    adm=mae('admission','random_forest')
    full=mae('full_encounter','random_forest')
    med=mae('admission','median_baseline')
    gap=g[(g.model=='random_forest')&(g.comparison=='admission minus full_encounter')].iloc[0]
    email=f'''Subject: Revised analysis and report for our BIOSTAT 625 project

Hi Aayush,

Thanks for putting the project together. I reviewed the code and report and prepared a revised analysis in a separate lizi_revision folder, keeping your original code and documentation unchanged.

The main changes were:
- Excluding discharge disposition from the admission predictors and treating diagnosis information as a separate sensitivity analysis.
- Encoding admission/discharge IDs as categorical variables and fitting preprocessing separately within each cross-validation training fold.
- Tuning the L1 and L2 penalties independently, adding a median baseline, and recording convergence checks for the revised custom solver.
- Adding numerical validation, patient-cluster bootstrap intervals, runtime scaling, and exploratory feature importance.
- Updating the report and figures from the rerun outputs, including the clarification that 1–14 days is a dataset inclusion criterion rather than censoring.

One important change in interpretation is that the conservative admission models did not outperform the median baseline: random-forest MAE was {adm:.2f} days versus {med:.2f} for the median baseline. The full-encounter forest achieved {full:.2f} days. I described this as a comparison of available information rather than an exact estimate of leakage.

I edited your original report while retaining its title and section structure, and included a Word tracked-change copy. The required submission PDF is generated with R Markdown. I also replaced the large raw CSV in this submission branch with a checksum-verified download script to meet the course requirement; your main branch is unchanged.

The PR is https://github.com/acsheth/BIOSTAT-625-Final-Project/pull/1. Could you review the methods, results and contribution statement? The AI disclosure briefly identifies ChatGPT and verification; prompt/output histories should be retained until grades are issued.

Best,
Lizi
'''
    (HERE/'email_to_aayush.txt').write_text(email)
    pr=f'''# Add isolated methods revision and reproduced LOS report

The original admission feature set includes discharge disposition, and preprocessing is fitted before the internal CV split. This additive revision separates prediction timelines, fits preprocessing within folds, and reruns the analysis with explicit convergence and numerical validation.

All new work lives under `lizi_revision/`. Original code and documentation are preserved. The inherited large raw CSV is excluded from this submission branch, as required by the assignment; a checksum-verified downloader provides a local ignored copy. Upstream main and history remain intact. The revised README identifies the new results as authoritative for this version; original website and slides retain the earlier analysis.

## Changes

- Conservative admission, diagnosis sensitivity and full-encounter sets; categorical admission/discharge IDs; explicit missingness handling.
- Separate grouped-CV selection of L1 and L2 penalties; mean and median baselines; fixed upstream RF architecture.
- Backtracking accelerated L1 solver, KKT diagnostics and independent SciPy reference checks.
- Paired patient-cluster bootstrap intervals, LOS-specific errors, runtime scaling and exploratory variable permutation importance.
- Data-driven report in PDF/Word/R Markdown, ggplot2 figures, CSV outputs and environment records.

## Results

Admission RF MAE: {adm:.4f} days; median baseline: {med:.4f}; full-encounter RF: {full:.4f}. The paired admission-to-full MAE reduction is {gap.mae_reduction:.4f} days (95% interval {gap.ci_low:.4f}–{gap.ci_high:.4f}). The gap describes this retrospective feature-set comparison, not a causal estimate or prospective performance.

## Validation

Ran `python -m lizi_revision.validate`, `python -m lizi_revision.analysis`, `python -m lizi_revision.supplement`, `python -m lizi_revision.verify_outputs`, and the R figure/report builds. Numerical reference checks cover zero and positive L1 penalties; patient overlap is zero; CV and final custom fits pass KKT checks; saved metrics match local predictions. Original file integrity is recorded in `outputs/verification.json`.

## Limits

Historical cohort, no verified feature timestamps, source inclusion restricted to 1–14 days, previously inspected holdout, and configuration-specific timings. Bootstrap intervals condition on fitted models. Authors should review contribution and AI-use statements before submission. No automatic merge is requested.
'''
    (HERE/'PULL_REQUEST.md').write_text(pr)
    guide='''# GitHub 协作和文件说明

本次采用独立分支 `lizi/methods-validation`，所有新增内容集中在 `lizi_revision/`。原始代码、结果和报告没有被覆盖。

## GitHub 上如何协作

1. 如果你已经是 Aayush 仓库的 collaborator，就把分支推送到同一仓库，再发 Pull Request。
2. 如果没有写权限，就 fork 到你的 GitHub 账号，把分支推送到自己的 fork，再向原仓库发 Pull Request。Fork 是你账号下的副本，不需要他先授予原仓库的写权限。
3. Pull Request 让对方逐项查看修改、评论和决定是否合并。在合并之前，他的 main 不会改变。

分支隔离是常见协作方式；代码额外集中在独立目录，是为了满足这次保留原文件的要求。通常团队也会在分支上直接修改原路径，但这次没有这样做。

## 你先看哪些文件

- `report/final_report.pdf`：可阅读的修订报告。
- `report/final_report.docx`：可继续编辑的 Word 版本。
- `CHANGES.md`：按问题列出的修改说明。
- `outputs/model_metrics.csv`：完整精度结果和区间。
- `figures/`：图的 PNG 和 PDF，均由 ggplot2 生成。
- `email_to_aayush.txt`：邮件草稿，尚未发送。
- `README.md`：完整复现命令与方法细节。

## 本地 Git 历史的说明

由于当前终端不能直接联网，本地起点来自 GitHub 官方下载的 ZIP，文件对应上游提交 `079deb626afc0cd42212513c89ad7d5dd380a358`。本地建立了快照提交用于验证原文件未改，不能将它当成真正的上游 Git 历史强行推送。提供的 `lizi_revision.patch` 可以在真实 clone 的独立分支上应用；也可以把同名目录加入 fork 分支。补丁新增修订目录，并将大体积原始 CSV 排除出提交文件树；下载脚本保留获取和校验数据的方式。

## 提交前仍需要的人类审阅

请和 Aayush 核对作者贡献，并保留 ChatGPT 的完整 prompt/output 历史直到成绩公布；报告不会声称你们已经完成尚未进行的人类审阅。结果已经由脚本复核，但仍需要理解方法和结论。GitHub 登录应在网页内完成，不要把密码或 token 发到聊天中。
'''
    (HERE/'COLLABORATION_ZH.md').write_text(guide)
    print('Wrote email draft, pull-request description and collaboration guide.')


if __name__=='__main__':
    main()
