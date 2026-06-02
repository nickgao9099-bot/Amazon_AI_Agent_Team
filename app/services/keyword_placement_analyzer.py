"""
关键词战略与广告位诊断

把广告数据从单纯指标表，整理成“关键词身份 + 广告位效率”的专家诊断上下文。
"""

from typing import Dict, List, Any
import re

import pandas as pd


PLACEMENTS = ["top_of_search", "rest_of_search", "product_pages", "unknown"]


def build_keyword_placement_diagnosis(
    ads_data: pd.DataFrame,
    business_context: Dict[str, Any] = None,
    top_n: int = 20,
) -> Dict[str, Any]:
    """构建关键词与广告位诊断结果。"""
    bc = business_context or {}
    target_acos = float(bc.get("target_acos", 25) or 25)
    strategic_keywords = _normalize_keyword_list(bc.get("strategic_keywords", []))

    result = {
        "keyword_strategy": {
            "core_keywords": strategic_keywords,
            "ranking_keywords": [],
            "profit_keywords": [],
            "long_tail_conversion_keywords": [],
            "exploration_keywords": [],
            "waste_candidates": [],
            "negative_protected_keywords": strategic_keywords,
        },
        "placement_summary": {},
        "keyword_placement_matrix": [],
        "placement_actions": [],
        "protected_keywords": strategic_keywords,
        "data_quality": {
            "has_keyword": False,
            "has_placement": False,
            "warnings": [],
        },
    }

    if ads_data is None or ads_data.empty:
        result["data_quality"]["warnings"].append("没有可用于关键词广告位诊断的数据")
        return result

    df = ads_data.copy()
    keyword_col = _first_existing(df, ["keyword", "targeting", "search_term", "customer_search_term", "match_type"])
    placement_col = _first_existing(df, ["placement"])

    result["data_quality"]["has_keyword"] = keyword_col is not None
    result["data_quality"]["has_placement"] = placement_col is not None

    if keyword_col is None:
        result["data_quality"]["warnings"].append("缺少关键词/投放对象字段，无法构建关键词战略分层")
        return result

    if placement_col is None:
        result["data_quality"]["warnings"].append("缺少广告位字段，已仅输出关键词战略分层")
        df["placement"] = "unknown"
        placement_col = "placement"

    df["_keyword_name"] = df[keyword_col].fillna("").astype(str).str.strip()
    df = df[df["_keyword_name"] != ""]
    if df.empty:
        result["data_quality"]["warnings"].append("关键词字段为空，无法构建诊断")
        return result

    df["_placement_key"] = df[placement_col].apply(normalize_placement)

    metric_cols = ["impressions", "clicks", "spend", "sales", "orders"]
    for col in metric_cols:
        if col not in df.columns:
            df[col] = 0

    keyword_totals = df.groupby("_keyword_name", dropna=False)[metric_cols].sum().reset_index()
    keyword_totals["_sort_spend"] = keyword_totals["spend"].astype(float)
    keyword_totals = keyword_totals.sort_values("_sort_spend", ascending=False).head(top_n)

    strategy_buckets = result["keyword_strategy"]

    for _, kw_row in keyword_totals.iterrows():
        keyword = kw_row["_keyword_name"]
        totals = _metrics_from_row(kw_row)
        strategy_type = classify_keyword(keyword, totals, strategic_keywords, target_acos)
        _append_strategy_bucket(strategy_buckets, strategy_type, keyword)

        kw_df = df[df["_keyword_name"] == keyword]
        placement_metrics = {}
        for placement in PLACEMENTS:
            p_df = kw_df[kw_df["_placement_key"] == placement]
            if p_df.empty:
                continue
            placement_metrics[placement] = _metrics_from_frame(p_df)

        diagnosis = _diagnose_keyword_placement(keyword, strategy_type, totals, placement_metrics, target_acos)
        result["keyword_placement_matrix"].append({
            "keyword": keyword,
            "strategy_type": strategy_type,
            "totals": totals,
            "placements": placement_metrics,
            "diagnosis": diagnosis,
        })

        action = _make_placement_action(keyword, strategy_type, placement_metrics, target_acos)
        if action:
            result["placement_actions"].append(action)

    result["placement_summary"] = _build_placement_summary(df)
    return result


def normalize_placement(value: Any) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return "unknown"
    if "top" in text and "search" in text:
        return "top_of_search"
    if ("rest" in text and "search" in text) or "other placements" in text:
        return "rest_of_search"
    if "product" in text or "detail" in text or "商品" in text:
        return "product_pages"
    if "搜索顶部" in text or "首页首位" in text:
        return "top_of_search"
    if "搜索其余" in text:
        return "rest_of_search"
    return "unknown"


def classify_keyword(
    keyword: str,
    metrics: Dict[str, Any],
    strategic_keywords: List[str],
    target_acos: float,
) -> str:
    kw_norm = _normalize_keyword(keyword)
    if any(sk and sk in kw_norm for sk in strategic_keywords):
        return "core_keyword"

    clicks = metrics.get("clicks", 0)
    orders = metrics.get("orders", 0)
    spend = metrics.get("spend", 0)
    acos = metrics.get("acos", 0)
    cvr = metrics.get("cvr", 0)

    if orders == 0 and clicks >= 10 and spend >= max(20, target_acos):
        return "waste_candidate"
    if orders > 0 and acos > target_acos * 1.2:
        return "ranking_keyword"
    if orders > 0 and (acos <= target_acos or cvr >= 8):
        return "profit_keyword"
    if orders > 0 and clicks < 20:
        return "long_tail_conversion_keyword"
    return "exploration_keyword"


def _append_strategy_bucket(buckets: Dict[str, List[str]], strategy_type: str, keyword: str):
    key_map = {
        "core_keyword": "core_keywords",
        "ranking_keyword": "ranking_keywords",
        "profit_keyword": "profit_keywords",
        "long_tail_conversion_keyword": "long_tail_conversion_keywords",
        "waste_candidate": "waste_candidates",
        "exploration_keyword": "exploration_keywords",
    }
    bucket = key_map.get(strategy_type, "exploration_keywords")
    if keyword not in buckets[bucket]:
        buckets[bucket].append(keyword)


def _diagnose_keyword_placement(
    keyword: str,
    strategy_type: str,
    totals: Dict[str, Any],
    placements: Dict[str, Dict[str, Any]],
    target_acos: float,
) -> str:
    if not placements:
        return "缺少广告位数据，仅能按关键词整体表现判断"

    worst = _worst_placement(placements)
    best = _best_placement(placements)
    if strategy_type == "core_keyword":
        return f"核心词需要保护，优先调广告位效率；表现较弱广告位为 {worst}，表现较好广告位为 {best}"
    if worst == "product_pages":
        return "Product Pages 消耗效率偏弱，优先检查竞品页流量质量或降低该广告位加价"
    if worst == "top_of_search" and totals.get("acos", 0) > target_acos:
        return "Top of Search 正在放大成本，需要确认这是打排名投入还是无效抢位"
    if best == "rest_of_search":
        return "Rest of Search 效率较好，适合保留基础出价并谨慎放量"
    return "广告位表现无明显单点异常，建议按关键词身份继续观察"


def _make_placement_action(
    keyword: str,
    strategy_type: str,
    placements: Dict[str, Dict[str, Any]],
    target_acos: float,
) -> Dict[str, Any]:
    if not placements:
        return {}

    for placement_key, metrics in placements.items():
        if metrics["spend"] <= 0:
            continue
        if metrics["orders"] == 0 and metrics["clicks"] >= 8:
            approval = strategy_type == "core_keyword"
            return {
                "priority": "P1" if approval else "P0",
                "keyword": keyword,
                "placement": placement_key,
                "recommendation": "降低广告位加价或拆分测试" if approval else "降低该广告位加价",
                "reason": f"{placement_key} 花费 ${metrics['spend']:.2f}，{metrics['clicks']} 次点击但无订单",
                "requires_approval": approval,
            }
        if metrics["acos"] > target_acos * 1.5 and metrics["orders"] > 0:
            return {
                "priority": "P1",
                "keyword": keyword,
                "placement": placement_key,
                "recommendation": "下调该广告位加价并观察 3 天",
                "reason": f"{placement_key} ACoS {metrics['acos']:.1f}% 明显高于目标 {target_acos:.1f}%",
                "requires_approval": strategy_type == "core_keyword",
            }
    return {}


def _build_placement_summary(df: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    summary = {}
    for placement in PLACEMENTS:
        p_df = df[df["_placement_key"] == placement]
        if not p_df.empty:
            summary[placement] = _metrics_from_frame(p_df)
    return summary


def _metrics_from_frame(df: pd.DataFrame) -> Dict[str, Any]:
    row = {col: df[col].sum() for col in ["impressions", "clicks", "spend", "sales", "orders"]}
    return _metrics_from_row(row)


def _metrics_from_row(row: Any) -> Dict[str, Any]:
    impressions = float(row.get("impressions", 0) or 0)
    clicks = int(row.get("clicks", 0) or 0)
    spend = float(row.get("spend", 0) or 0)
    sales = float(row.get("sales", 0) or 0)
    orders = int(row.get("orders", 0) or 0)
    return {
        "impressions": int(impressions),
        "clicks": clicks,
        "spend": round(spend, 2),
        "sales": round(sales, 2),
        "orders": orders,
        "ctr": round(clicks / impressions * 100, 2) if impressions else 0,
        "cpc": round(spend / clicks, 2) if clicks else 0,
        "cvr": round(orders / clicks * 100, 2) if clicks else 0,
        "acos": round(spend / sales * 100, 2) if sales else 0,
        "roas": round(sales / spend, 2) if spend else 0,
    }


def _worst_placement(placements: Dict[str, Dict[str, Any]]) -> str:
    return max(placements, key=lambda key: (placements[key]["acos"], placements[key]["spend"]))


def _best_placement(placements: Dict[str, Dict[str, Any]]) -> str:
    profitable = {k: v for k, v in placements.items() if v["orders"] > 0}
    pool = profitable or placements
    return min(pool, key=lambda key: (pool[key]["acos"] if pool[key]["acos"] > 0 else 9999, -pool[key]["orders"]))


def _first_existing(df: pd.DataFrame, candidates: List[str]) -> str:
    lower_map = {str(c).lower(): c for c in df.columns}
    for candidate in candidates:
        if candidate.lower() in lower_map:
            return lower_map[candidate.lower()]
    return None


def _normalize_keyword_list(value: Any) -> List[str]:
    if isinstance(value, str):
        raw = re.split(r'[\n,，]+', value)
    else:
        raw = value or []
    return [_normalize_keyword(k) for k in raw if str(k).strip()]


def _normalize_keyword(value: Any) -> str:
    return re.sub(r'\s+', ' ', str(value or "").strip().lower())
