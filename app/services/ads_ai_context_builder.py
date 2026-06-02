"""
广告 AI 诊断上下文构建器

从规则分析结果中提取压缩后的结构化 JSON，供大模型使用。

原则：
- 不发送完整原始数据，只发送关键摘要和候选问题
- 每个候选列表最多保留 Top 20 条
- 所有指标由本地 Pandas 计算，不给 AI 算
- 缺失报表/字段写入 data_quality
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional

import pandas as pd

from app.utils.constants import Priority
from app.services.keyword_placement_analyzer import build_keyword_placement_diagnosis

TOP_N = 20  # 每个候选列表最多保留条数


def build_ads_ai_context(
    ads_summary: Dict[str, Any],
    recommendations: List[Dict[str, Any]],
    ads_data: pd.DataFrame = None,
    loaded_files: List[str] = None,
    row_counts: Dict[str, int] = None,
    expected_reports: List[str] = None,
    field_warnings: List[str] = None,
    business_context: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """
    构建广告 AI 诊断上下文

    Args:
        ads_summary:      广告汇总数据（来自 calculate_campaign_summary）
        recommendations:  规则引擎生成的建议列表
        loaded_files:     已加载的文件名列表，如 ['report1.csv', 'report2.xlsx']
        row_counts:       每个文件的行数，如 {'report1.csv': 5000}
        expected_reports: 期望存在的报表类型，如 ['Search Term', 'Campaign', 'Targeting']
        field_warnings:   字段缺失警告，如 ['缺少 orders 字段', '缺少 keyword 字段']
        business_context:  用户自定义业务背景

    Returns:
        结构化 AI 诊断上下文（纯 Python dict，调用方负责序列化）
    """
    bc = business_context or {}

    context = {
        "business_context": _build_business_context(bc),
        "overall_summary": _build_overall_summary(ads_summary),
        "rule_findings": _build_rule_findings(recommendations),
        "keyword_placement_diagnosis": build_keyword_placement_diagnosis(
            ads_data,
            business_context=bc,
        ),
        "data_quality": _build_data_quality(
            loaded_files, row_counts, expected_reports, field_warnings, ads_summary
        ),
        "constraints": _build_constraints(),
    }

    return context


# ==================== 子模块构建 ====================


def _build_business_context(bc: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "marketplace": bc.get("marketplace", "Amazon US"),
        "goal": bc.get("goal", bc.get("campaign_goal", "balance_profit_and_ranking")),
        "target_acos": bc.get("target_acos", 25),
        "strategic_keywords": bc.get("strategic_keywords", []),
    }


def _build_overall_summary(ads_summary: Dict[str, Any]) -> Dict[str, Any]:
    """构建总体指标（全部由 Pandas 本地计算，不给 AI 算）"""
    return {
        "impressions": int(ads_summary.get("total_impressions", 0)),
        "clicks": int(ads_summary.get("total_clicks", 0)),
        "spend": round(float(ads_summary.get("total_spend", 0)), 2),
        "sales": round(float(ads_summary.get("total_sales", 0)), 2),
        "orders": int(ads_summary.get("total_orders", 0)),
        "ctr": round(float(ads_summary.get("overall_ctr", 0)), 2),
        "cpc": round(float(ads_summary.get("overall_cpc", 0)), 2),
        "cvr": round(float(ads_summary.get("overall_cvr", 0)), 2),
        "acos": round(float(ads_summary.get("overall_acos", 0)), 2),
        "roas": round(float(ads_summary.get("overall_roas", 0)), 2),
    }


def _build_rule_findings(recommendations: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    从规则建议中提取候选问题，分类打包。

    分类逻辑：
    - waste_terms:   P0 / 暂停(PAUSE) / 高花费无转化 / 严重亏损
    - high_acos_terms:  ACoS 超标（偏高但有转化）
    - potential_terms:  表现优秀（低 ACoS / 高转化 / 正向建议升 bid）
    - exact_candidates: 建议加入 Exact 匹配的关键词
    - high_ctr_low_cvr_terms:  CTR 高 CVR 低（流量不精准或承接问题）
    - campaign_issues:  Campaign 级别异常 / 预算问题 / 结构问题
    - budget_issues:    花费不均 / 预算耗尽
    - placement_issues: 版位效率差异（暂留空，后续版本实现）
    """

    findings = {
        "waste_terms": [],
        "high_acos_terms": [],
        "potential_terms": [],
        "exact_candidates": [],
        "high_ctr_low_cvr_terms": [],
        "campaign_issues": [],
        "budget_issues": [],
        "placement_issues": [],
    }

    for rec in recommendations:
        entry = _make_finding_entry(rec)

        action = rec.get("action", "")
        priority = rec.get("priority", "")
        issue = rec.get("issue", "")
        obj_type = rec.get("object_type", "")

        # 烧钱词
        if priority == "P0" and (action == "暂停" or action in ("PAUSE", "Pause")):
            findings["waste_terms"].append(entry)

        # 高 ACoS 词
        elif "ACoS" in issue and ("超" in issue or "高" in issue or "偏高" in issue):
            findings["high_acos_terms"].append(entry)

        # CTR 高 CVR 低
        elif ("CTR" in issue or "点击率" in issue) and ("CVR" in issue or "转化率" in issue):
            findings["high_ctr_low_cvr_terms"].append(entry)

        # 潜力词（优秀 / 建议提价 / 低 ACoS）
        elif ("优秀" in issue or action in ("提高竞价", "提高出价", "RAISE_BID", "Raise Bid")
              or ("ACoS" in issue and "低" in issue)):
            findings["potential_terms"].append(entry)

        # Exact 候选
        elif "Exact" in action or "exact" in action or "精准" in issue:
            findings["exact_candidates"].append(entry)

        # Campaign 级别
        elif obj_type in ("Campaign", "campaign") or "Campaign" in priority:
            findings["campaign_issues"].append(entry)

        # 预算相关
        elif "预算" in issue or "budget" in issue.lower() or action in ("增加预算",):
            findings["budget_issues"].append(entry)

        # 默认归入高 ACoS（兜底）
        else:
            findings["high_acos_terms"].append(entry)

    # 每个列表截断到 Top 20
    for key in findings:
        findings[key] = findings[key][:TOP_N]

    return findings


def _make_finding_entry(rec: Dict[str, Any]) -> Dict[str, Any]:
    """格式化单条规则发现"""
    return {
        "object_name": rec.get("object_name", "Unknown"),
        "object_type": rec.get("object_type", "Keyword"),
        "priority": rec.get("priority", "P2"),
        "issue": rec.get("issue", ""),
        "metrics": rec.get("current_metrics", {}),
        "action": rec.get("action", ""),
        "reasoning": rec.get("reasoning", ""),
        "risk_level": rec.get("risk_level", "低"),
    }


def _build_data_quality(
    loaded_files: List[str] = None,
    row_counts: Dict[str, int] = None,
    expected_reports: List[str] = None,
    field_warnings: List[str] = None,
    ads_summary: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """构建数据质量报告"""

    loaded = loaded_files or []
    counts = row_counts or {}
    expected = expected_reports or []
    warnings = field_warnings or []

    # 检测缺失报表
    missing = [r for r in expected if not any(r.lower() in f.lower() for f in loaded)]

    # 自动生成字段缺失警告
    if ads_summary:
        if ads_summary.get("total_orders", -1) <= 0 and ads_summary.get("total_impressions", 0) > 0:
            warnings.append("缺少 orders 字段，无法计算 CVR")
        if not ads_summary.get("total_impressions"):
            warnings.append("缺少 impressions 字段或全部为 0")

    return {
        "loaded_reports": [{"name": f, "rows": counts.get(f, 0)} for f in loaded],
        "missing_reports": missing,
        "row_counts": counts,
        "warnings": warnings,
    }


def _build_constraints() -> Dict[str, Any]:
    return {
        "do_not_auto_execute": True,
        "avoid_negating_strategic_keywords": True,
        "high_risk_requires_approval": True,
        "output_language": "zh-CN",
    }


# ==================== 文件保存 ====================


def generate_context_filename() -> str:
    """生成带时间戳的文件名"""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"ads_ai_context_{ts}.json"


def save_context(context: Dict[str, Any], output_dir: str = None) -> str:
    """
    保存 AI 上下文 JSON 到文件

    Args:
        context:    AI 诊断上下文
        output_dir: 输出目录，默认 outputs/ai_context/

    Returns:
        保存的完整文件路径
    """
    if output_dir is None:
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)
        )))
        output_dir = os.path.join(project_root, "outputs", "ai_context")

    os.makedirs(output_dir, exist_ok=True)

    filename = generate_context_filename()
    filepath = os.path.join(output_dir, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(context, f, indent=2, ensure_ascii=False)

    return filepath
