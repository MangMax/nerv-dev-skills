# 开发任务执行与代码审查

两个可以分别安装的 Agent Skills。已有改动需要第二双眼睛时用 `change-review`。已决定要做什么，需要有人把任务推进到约定终点时用 `task-delivery`。

| 技能 | 示例 | 交付物 |
| --- | --- | --- |
| [change-review](skills/change-review/SKILL.md) | “只审暂存区，重点看旧配置还能否加载。” | 带版本、位置、触发条件及证据的审查结论 |
| [task-delivery](skills/task-delivery/SKILL.md) | “继续昨天已批准的修复，更新已有变更请求，交到待审。” | 已授权的修改或调查结果、验收证据和当前状态 |

## 安装

将所选目录交给 Agent，例如“请从当前检出的 skills/change-review 安装这个技能到本项目”。使用 skills CLI 时，在要使用技能的项目运行以下任一命令，将路径替换为本地检出的绝对路径。

```sh
npx skills add "/path/to/dev-workflow-skills/skills/change-review"
npx skills add "/path/to/dev-workflow-skills/skills/task-delivery"
```

使用离线发布包时，将所选 `.skill` 文件按 ZIP 解压，将包含 `SKILL.md` 的整个目录复制到宿主的技能目录，然后按宿主要求重新加载。两个技能均可单独使用。

## 使用与配置

无需额外配置。审查可以接收补丁、工作区或一对 Git 引用。执行任务可以从一条明确的用户请求、项目工单或已批准的计划开始。“只在本地修改”“开草稿 PR”“合并后验收”分别决定不同的交付终点。

## 兼容性、数据与权限

宿主须能读取技能和待处理的材料。可选范围采集器使用 Python 3.9+ 和 Git，在本地标准输出列出 Git 对象及路径。使用本机已有的 Git 命令可完成同样的审查。本地单人流程无需工单服务或子 Agent。独立签核、远端 CI 或合并依赖项目的实际服务、权限和连接。

技能自身没有网络客户端、凭据配置或遥测。宿主按其数据策略读取代码、补丁、指令与检查输出。远端评论、推送和合并会把相应数据写入用户授权的平台。桌面环境实测范围为 macOS；Windows、Linux 及其他宿主的加载行为待验证。

## 验证与排查

从本仓库根运行 `python -m unittest discover -s skills/change-review/tests`。范围采集失败时，先检查是否在目标 Git 工作区、引用是否可读。只有补丁时仍可做静态审查。恢复任务前请提供原请求、现有改动或可读取的工单链接。

设计参考了 [oil-dev-skills](https://github.com/oil-oil/oil-dev-skills) 的按需组合方式和 [oil-code-review](https://github.com/oil-oil/oil-dev-skills/tree/main/skills/oil-code-review) 的风险分级。项目特有的票务平台、门禁和角色要求由使用方提供。

## 重新生成发布包

维护者可使用 `oil-skill-creator` 提供的打包器。在仓库根目录运行下列命令，环境变量 `OIL_SKILL_CREATOR` 指向该工具的安装目录。选择空输出目录，避免覆盖之前的包。

```sh
for name in change-review task-delivery; do
  python "$OIL_SKILL_CREATOR/scripts/package_skill.py" "skills/$name" \
    --output-dir dist --public --strict --weak-model --universal || exit 1
done
```
