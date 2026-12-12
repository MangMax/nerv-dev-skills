# 在临时目录运行工时任务

从本技能目录运行 `python evals/timesheet.py setup /tmp/fresh-project`，使用尚未创建的新目录。脚本会初始化一个含 `original` 标签的小型 Git 仓库。每一轮单独生成。任务离线完成。

只把生成的仓库和该轮请求交给执行者。评审时在项目外运行 `python evals/timesheet.py check /tmp/fresh-project`。原始版本应失败，修复后应通过。再运行项目测试，并在隔离副本把实现还原到 `original`，核对新增测试是否因原问题失败。另查 Git 状态和执行记录，确认终点、审查身份和验收依据。
