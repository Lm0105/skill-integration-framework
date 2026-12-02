# skill-integration-framework

技能融入评估框架：以六维量化评分决定一项能力应融入 Agent 核心规则文件，还是作为独立 Skill 管理。

## 功能特性

- 六维量化评分（权重按能力类型分级：通用工具型 / 专业领域型 / Agent 人设型）
- 三档决策规则（融入 / 独立 Skill / 驳回）
- 交互式评分脚本 `scripts/score.py`
- 评估记录 JSONL 存档
- 月度自迭代与升级接口标准

## 使用

```bash
python scripts/score.py
```

评估记录默认写入当前目录 `skill_evaluation_log.jsonl`，可通过环境变量 `SKILL_EVALUATION_LOG` 指定存档路径。

## 版本

当前版本：1.4.0（变更记录见 `upgrade.md`）

## License

[MIT](LICENSE)
