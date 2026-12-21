# 模型评测流程 v1

从“要用模型做什么”到“哪些证据足以支持选型”，用同一套记录串起需求、题目、回答、判分、报告和复测。巴奴点餐助手是完整示例。通用方法也适用于其他任务，业务阈值需另行确认。

| 你要做什么 | 从哪里开始 |
|---|---|
| 第一次组织评测 | [全流程操作手册](docs/workflow.md) · [方案模板](skills/model-evaluation/assets/plan-template.md) |
| 看这套方法改过什么 | [v1 变更记录](CHANGELOG.md) · [24 项已确认修订与原始分歧](skills/model-evaluation/references/source-decisions.md) |
| 复用点餐题库和评分规则 | [案例说明](examples/banu/README.md) · [场景话术](examples/banu/scenarios.json) · [逐题判法](examples/banu/cases.json) |
| 开始留证、撰写报告 | [执行记录模板](templates/README.md) · [报告模板](templates/report.md) |
| 回看历史结论及待补证据 | [20 题初测与复测清单](docs/pilot.md) · [匿名分值](examples/banu/pilot.csv) |

## 在本地复核 v1

在仓库根目录使用 Python 3.9 或以上版本，只用标准库。

```sh
python3 scripts/verify.py
```

命令检查两套设计集各 200 条的结构，重建文档，按 20 道初测题复算四组整题判对数（6、17、12、16）和 12 个主观均分。输出写入可重新生成的 `build/`，不调用模型、不连接飞书。

- `cases.xml` 和 `scenarios.xml` 是飞书文档内容片段，前者含判分规则，后者是话术集。
- `inputs.jsonl` 只含判分集的编号、前文与话术。使用时按题附所需参考资料，编号留给执行器。
- `pilot-summary.csv` 含整题通过率、各档分布和分场景判对数。

**结论边界**　初测只支持优先复测模型 2、以模型 4 对照。两者净差 1 题，缺少分项证据、红线判定和运行记录。两套设计集各有用途，不能据此报告 400 题实测成绩。

## 用 Codex 设计下一轮

[model-evaluation](skills/model-evaluation/SKILL.md) 负责评测方案、标准和设计用例。可把下面这段话与项目资料一起提供给已安装该技能的 Codex。

> 使用 $model-evaluation。先列出本轮要支持的业务决定、评测边界和影响判分的未知条件。确认后，给出按场景拆分的检查项、评测集设计、判分依据、失败处理和复测方案。把本轮改动与上版逐项对照。

跑测、复核、写报告和发布由项目团队按手册执行。原始对话、模型身份映射、受限文档和访问凭据保存在授权环境。仓库只保留可复用资料、合成用例和匿名评分。
