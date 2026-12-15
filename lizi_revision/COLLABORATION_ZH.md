# GitHub 协作和文件说明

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
