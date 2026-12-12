# 开发任务执行与代码审查

可以分别安装，也可以让 `nerv-do` 在交付过程中调用 `nerv-review`。

- 已有代码或界面改动，需要审查是否能合入时，用 `nerv-review`。
- 已经决定要做什么，需要把任务推进到约定终点（本地修改、调查报告、PR/MR 或合并）时，用 `nerv-do`。

| 技能 | 典型用法 | 交付什么 |
| --- | --- | --- |
| [nerv-review](skills/nerv-review/SKILL.md) | “只审暂存区，重点看旧配置还能否加载。” | 带版本、位置、触发反例和验证依据的审查结论 |
| [nerv-do](skills/nerv-do/SKILL.md) | “继续昨天已批准的修复，更新已有 PR，交到待审。” | 已授权的修改或调查结论、实测验收证据和当前状态 |

## 安装

让 Agent 安装时可以直接说：“请从 https://github.com/MangMax/nerv-dev-skills 安装 `nerv-review` 到当前项目。”要执行任务时，把技能名换成 `nerv-do`。

在目标项目目录运行下面的命令即可一起安装。

```sh
npx skills add MangMax/nerv-dev-skills --skill nerv-do nerv-review
```

只需一个技能时选对应命令。

```sh
npx skills add MangMax/nerv-dev-skills --skill nerv-review
npx skills add MangMax/nerv-dev-skills --skill nerv-do
```

也可以从 [GitHub Releases](https://github.com/MangMax/nerv-dev-skills/releases) 下载所需的 `.skill` 包，按 ZIP 解压，将包含 `SKILL.md` 的整个目录复制到宿主技能目录后重新加载。两个技能彼此独立，按需安装其一或同时安装均可。

## 使用与配置

例如“修复导出时漏掉跨项目同号记录的问题，更新已有 PR，验证通过后合并”。`nerv-do` 先复现遗漏，修复后按验收条件核对结果。合并前交给 `nerv-review` 审查。需要修正就带着反例回到实施者，再审新版本。项目要求独立签核时，作者自审仍须等待独立结论。

也可以只做其中一步。

- `nerv-review` 可直接审查补丁文件、本地工作区（含暂存区）或一对 Git 引用。
- `nerv-do` 可从一条明确的用户请求、项目工单或已批准计划开工；“只要本地修改”“开草稿 PR”“合并后验收”分别对应不同的交付终点。

## 兼容性、数据与权限

- **本地依赖**：宿主须能读取技能目录和待处理材料。`nerv-review` 可选的范围采集脚本需要 Python 3.9+ 和 Git，只在本地标准输出打印版本、路径与差异统计。提交比较的 `--details` 需要 Git 支持 `--attr-source`；也可以直接用本机 Git 命令完成同样审查。本地单人流程不依赖工单服务或子 Agent。
- **远端能力**：独立签核、远端 CI、发表评论、推送或合并依赖项目自身的平台服务、网络与用户授权。
- **数据边界与平台**：技能本身不含网络客户端、凭据配置或遥测。宿主按自身数据策略读取代码、补丁、指令和检查输出；远端评论、推送与合并会把对应内容写入用户授权的平台。桌面环境实测范围为 macOS；Windows、Linux 及其他宿主的加载行为待验证。

## 验证与排查

在仓库根目录运行以下命令，验证范围采集脚本：

```sh
python -m unittest discover -s skills/nerv-review/tests
```

排查要点：

- 范围采集失败时，先确认当前目录位于目标 Git 工作区，且传入的分支或提交引用可读。
- 手里只有补丁文件、没有完整仓库时，仍可做静态审查（超出补丁范围的上下文保留判断）。
- 恢复中断的任务前，请提供原请求、现有改动位置或可读的工单/PR 链接。

设计参考了 [oil-dev-skills](https://github.com/oil-oil/oil-dev-skills) 的按需组合方式和 [oil-code-review](https://github.com/oil-oil/oil-dev-skills/tree/main/skills/oil-code-review) 的风险分级。项目特有的工单平台、门禁命令和角色要求由使用方自行提供。

## 维护和打包

PR 和 `main` 上的[轻量检查](.github/workflows/skills.yml)会严格校验两个技能，核对本地链接、评测输入和包内文件，再从解压的审查包运行 Git 回归测试。它不需要模型凭据。技能是否会在合适的时机交审、能否找到真实缺陷，另用[任务样例](skills/nerv-do/evals/fixture.md)和[审查样例](skills/nerv-review/evals/evals.json)评估。

从仓库根目录执行以下命令。`OIL_SKILL_CREATOR` 指向 [oil-skill-creator](https://github.com/oil-oil/oil-skill-creator) 的安装目录。需要复现 CI 时，使用工作流中固定的提交和 Python 3.12。输出目录须为新目录。

```sh
python scripts/build_release.py --creator "$OIL_SKILL_CREATOR" --output dist/build
```

产出两个独立的 `.skill` 包和 `SHA256SUMS`。安装包不含评测输入。下载发布包后，在同一目录用 `shasum -a 256 -c SHA256SUMS` 校验两个包。
