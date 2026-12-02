#!/usr/bin/env python3
"""
技能融入框架 - 自动化评分脚本 v1.0
2026-06-29
量化六维评分，输出结构化评估结论
"""

import json
import os
import sys
from datetime import datetime, timezone, timedelta

# ── 量化评分维度表 ──────────────────────────────────────────────
WEIGHTS = {
    "A": {"D1": 0.20, "D2": 0.15, "D3": 0.15, "D4": 0.15, "D5": 0.20, "D6": 0.15},  # 通用工具型
    "B": {"D1": 0.15, "D2": 0.20, "D3": 0.15, "D4": 0.25, "D5": 0.15, "D6": 0.10},  # 专业领域型
    "C": {"D1": 0.20, "D2": 0.15, "D3": 0.15, "D4": 0.20, "D5": 0.25, "D6": 0.05},  # Agent/人设型
}

# ── 量化评分细则（每维度 1-5 分，精确对应） ───────────────────────
# D1 能力独立性：依赖外部程度
D1_RULES = {
    5: "完全自足（纯逻辑/算法，无外部依赖）",
    4: "轻度依赖（稳定标准库，无API调用）",
    3: "中度依赖（稳定API/标准工具，替代成本低）",
    2: "较强依赖（第三方平台/API，有限替代方案）",
    1: "强依赖（外部API不稳定/商业付费/平台依赖）",
}

# D2 使用频率：用户实际使用该能力的频次
D2_RULES = {
    5: "高频（几乎每天使用，或用户明确长期依赖）",
    4: "较高（每周多次使用）",
    3: "常规（每周1-3次，或按项目周期规律使用）",
    2: "较低（每月1-4次）",
    1: "偶尔（每月不足1次，或从未主动触发）",
}

# D3 稳定性：技术栈稳定程度
D3_RULES = {
    5: "极高稳定（核心逻辑不变，数年无需更新）",
    4: "高度稳定（偶有配置更新，不影响核心逻辑）",
    3: "中度稳定（版本迭代影响较小，有维护记录）",
    2: "不太稳定（版本更新频繁，需定期维护）",
    1: "不稳定（API/工具常变，维护成本高）",
}

# D4 知识沉淀性：是否包含可复用知识/方法论
D4_RULES = {
    5: "强知识型（包含专业框架/方法论/专家经验，可独立积累）",
    4: "较高知识型（包含配置规范/业务规则，可沉淀复用）",
    3: "中等沉淀（部分参数/模板可复用）",
    2: "较低沉淀（执行逻辑为主，知识复用价值有限）",
    1: "无知识沉淀（纯执行层，调用即完成，无复用性）",
}

# D5 推理依赖度：执行是否需要复杂推理/判断
D5_RULES = {
    5: "深度推理（需要复杂判断/多因素权衡/创意生成）",
    4: "较高推理（需要上下文理解/多步骤逻辑）",
    3: "中等推理（需要根据输入做判断，有一定规则）",
    2: "较低推理（规则较固定，仅需简单条件判断）",
    1: "固定执行（IF-THEN 规则固定，无需推理）",
}

# D6 与助手人设契合度：是否符合"商务助理"核心定位
D6_RULES = {
    5: "核心业务直接支撑（商保/招商/运营/日程管理等核心场景）",
    4: "强相关（办公提效、学习研究等商务助理典型场景）",
    3: "边缘相关（对商务工作有一定辅助价值）",
    2: "较弱相关（偏向个人兴趣/通用工具类）",
    1: "不相关或偏离（娱乐/个人爱好/与商务助理定位无关）",
}

SCORING_RULES = {
    "D1": D1_RULES,
    "D2": D2_RULES,
    "D3": D3_RULES,
    "D4": D4_RULES,
    "D5": D5_RULES,
    "D6": D6_RULES,
}

# ── 决策规则 ────────────────────────────────────────────────────
def decide(score: float, skill_type: str) -> dict:
    """根据综合分和能力类型输出决策结论"""
    if skill_type == "A":
        return {
            "decision": "独立 Skill",
            "reason": "A类（通用工具型）强制独立Skill，永不合入SOUL.md",
            "integration": "独立Skill",
            "soul_entry": False,
        }
    if skill_type == "C":
        return {
            "decision": "独立 Skill",
            "reason": "C类（Agent/人设型）强制独立Skill，不融入SOUL.md",
            "integration": "agents/目录 + SOUL.md引用",
            "soul_entry": False,
        }
    # B类按分判定
    if score >= 4.0:
        return {
            "decision": "融入 SOUL.md",
            "reason": f"综合分 {score:.2f} ≥ 4.0，建议融入SOUL.md原生能力",
            "integration": "SOUL.md核心能力区",
            "soul_entry": True,
        }
    elif score >= 2.5:
        return {
            "decision": "独立 Skill",
            "reason": f"综合分 {score:.2f} 介于 2.5-3.9，建议独立Skill",
            "integration": "独立Skill + SOUL.md引用声明",
            "soul_entry": False,
        }
    else:
        return {
            "decision": "驳回",
            "reason": f"综合分 {score:.2f} < 2.5，建议不引入",
            "integration": "不引入",
            "soul_entry": False,
        }


# ── 交互式评分 ───────────────────────────────────────────────────
def interactive_score() -> dict:
    print("\n=== 技能融入评估 - 量化评分 ===\n")

    skill_name = input("【输入】技能名称: ").strip()
    skill_source = input("【输入】技能来源 (SkillHub/GitHub/用户指定/自研): ").strip()
    skill_type = input("【输入】能力类型 (A=通用工具 / B=专业领域 / C=Agent人设): ").strip().upper()

    while skill_type not in ("A", "B", "C"):
        print("  输入无效，请输入 A / B / C")
        skill_type = input("【输入】能力类型 (A=通用工具 / B=专业领域 / C=Agent人设): ").strip().upper()

    print("\n--- 六维量化评分（每项 1-5 分）---")
    print("  1=很差  2=较差  3=一般  4=较好  5=很好\n")

    scores = {}
    for dim, rules in SCORING_RULES.items():
        print(f"【{dim}】量化标准：")
        for score_val, desc in rules.items():
            print(f"  {score_val} — {desc}")
        while True:
            try:
                val = int(input(f"  评分 (1-5): ").strip())
                if 1 <= val <= 5:
                    scores[dim] = val
                    break
                else:
                    print("  请输入 1-5 的整数")
            except ValueError:
                print("  请输入 1-5 的整数")

    # 计算加权总分
    weights = WEIGHTS[skill_type]
    total = sum(scores[d] * weights[d] for d in weights)

    # 输出决策
    decision = decide(total, skill_type)
    type_labels = {"A": "通用工具型", "B": "专业领域型", "C": "Agent/人设型"}

    print("\n" + "=" * 40)
    print("【评估结果】")
    print(f"  技能名称: {skill_name}")
    print(f"  能力类型: {skill_type} - {type_labels[skill_type]}")
    print(f"\n  六维评分:")
    for dim, val in scores.items():
        print(f"    {dim}: {val}")
    print(f"\n  综合分: {total:.2f} / 5.0")
    print(f"  决策: {decision['decision']}")
    print(f"  理由: {decision['reason']}")
    print(f"  融入方式: {decision['integration']}")
    print("=" * 40)

    # 生成评估记录
    record = {
        "timestamp": datetime.now(timezone(timedelta(hours=8))).isoformat(),
        "skill_name": skill_name,
        "source": skill_source,
        "skill_type": skill_type,
        "type_label": type_labels[skill_type],
        "scores": scores,
        "weights": weights,
        "total_score": round(total, 3),
        "decision": decision["decision"],
        "reason": decision["reason"],
        "integration": decision["integration"],
        "soul_entry": decision["soul_entry"],
    }
    return record


def save_record(record: dict, log_path: str = None):
    """追加评估记录到JSONL文件"""
    if log_path is None:
        log_path = os.environ.get("SKILL_EVALUATION_LOG", "skill_evaluation_log.jsonl")
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"\n  [已存档] → {log_path}")
    except Exception as e:
        print(f"\n  [存档失败] {e}")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--help":
        print(__doc__)
        return

    record = interactive_score()

    save = input("\n是否保存评估记录？(Y/N): ").strip().upper()
    if save == "Y":
        save_record(record)

    print("\n评估完成。")


if __name__ == "__main__":
    main()
