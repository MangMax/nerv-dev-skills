# 开发任务执行与代码审查

按手里的任务选一个技能即可。

- 已有代码或界面改动，需要审查是否能合入时，用 `nerv-review`。
- 已经决定要做什么，需要把任务推进到约定终点（本地修改、调查报告、PR/MR 或合并）时，用 `nerv-do`。

| 技能 | 典型用法 | 交付什么 |
| --- | --- | --- |
| [nerv-review](skills/nerv-review/SKILL.md) | “只审暂存区，重点看旧配置还能否加载。” | 带版本、位置、触发反例和验证依据的审查结论 |
| [nerv-do](skills/nerv-do/SKILL.md) | “继续昨天已批准的修复，更新已有 PR，交到待审。” | 已授权的修改或调查结论、实测验收证据和当前状态 |

## 安装

让 Agent 安装时可以直接说：“请从 https://github.com/MangMax/nerv-dev-skills 安装 `nerv-review` 到当前项目。”要执行任务时，把技能名换成 `nerv-do`。

在目标项目目录运行对应命令即可单独安装：

```sh
npx skills add MangMax/nerv-dev-skills --skill nerv-review
npx skills add MangMax/nerv-dev-skills --skill nerv-do
```

也可以从 [GitHub Releases](https://github.com/MangMax/nerv-dev-skills/releases) 下载所需的 `.skill` 包，按 ZIP 解压，将包含 `SKILL.md` 的整个目录复制到宿主技能目录后重新加载。两个技能彼此独立，按需安装其一或同时安装均可。

## 使用与配置

无需额外配置即可上手：

- `nerv-review` 可直接审查补丁文件、本地工作区（含暂存区）或一对 Git 引用。
- `nerv-do` 可从一条明确的用户请求、项目工单或已批准计划开工；“只要本地修改”“开草稿 PR”“合并后验收”分别对应不同的交付终点。

## 兼容性、数据与权限

- **本地依赖**：宿主须能读取技能目录和待处理材料。`nerv-review` 可选的范围采集脚本需要 Python 3.9+ 和 Git，只在本地标准输出打印 Git 对象与路径；也可以直接用本机 Git 命令完成同样审查。本地单人流程不依赖工单服务或子 Agent。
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

## 重新生成发布包

维护者可使用 `oil-skill-creator` 提供的打包器。在仓库根目录运行下列命令，环境变量 `OIL_SKILL_CREATOR` 指向该工具的安装目录。下面的命令为每次打包创建一个新目录，并在成功后显示其路径。

```sh
mkdir -p dist
output_dir=$(mktemp -d dist/build.XXXXXX) || exit 1
for name in nerv-review nerv-do; do
  python "$OIL_SKILL_CREATOR/scripts/package_skill.py" "skills/$name" \
    --output-dir "$output_dir" --public --strict --weak-model --universal || exit 1
done
echo "$output_dir"
```
