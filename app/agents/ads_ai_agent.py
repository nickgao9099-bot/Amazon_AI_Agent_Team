"""
AI 广告深度诊断 Agent
编排：读取上下文 → 调用 LLM → 解析 JSON → 写入审批中心 → 保存结果
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable

from app.services.llm_client import get_llm_client, load_ai_settings
from app.services.database import get_database


def run_ads_ai_diagnosis(
    ads_ai_context: Dict[str, Any],
    ai_settings: Dict[str, Any] = None,
    progress_callback: Callable = None,
) -> Dict[str, Any]:
    """
    执行 AI 深度诊断（基于预构建的 ads_ai_context）

    Args:
        ads_ai_context: 由 ads_ai_context_builder 生成的压缩上下文
        ai_settings: AI 配置，优先此参数，其次从 config/ai_settings.json 加载
        progress_callback: 进度回调 fn(step_name, step_idx, total, detail)

    Returns:
        {
            "success": bool,
            "mode": "ai" | "template",
            "ai_diagnosis": dict,   # AI 返回的结构化结果
            "error": str or None,
            "pending_approvals": int,
            "saved_path": str,      # 保存的 JSON 文件路径
        }
    """
    result = {
        "success": False,
        "mode": "template",
        "ai_diagnosis": None,
        "error": None,
        "pending_approvals": 0,
        "saved_path": None,
    }

    try:
        # ---- 加载配置 ----
        settings = ai_settings or load_ai_settings()
        api_key = settings.get("api_key", "")
        enable_ai = settings.get("enable_ai_diagnosis", False)

        if not enable_ai or not api_key:
            if progress_callback:
                progress_callback("检查配置", 1, 3, "未启用 AI 或无 API Key，使用模板回退")

            diagnosis = _template_diagnosis(ads_ai_context)
            result["success"] = True
            result["ai_diagnosis"] = diagnosis
            result["mode"] = "template"
            return result

        # ---- 调用 LLM ----
        if progress_callback:
            progress_callback("调用 AI 模型", 2, 3,
                            f"模型: {settings.get('model_name', 'unknown')}")

        llm = get_llm_client()
        llm.configure(
            api_key=api_key,
            api_base=settings.get("api_base_url"),
            model=settings.get("model_name", "gpt-4o-mini"),
            verify_ssl=settings.get("verify_ssl", True),
        )

        temp = settings.get("temperature", 0.2)
        max_tok = settings.get("max_tokens", 4000)

        success, diagnosis, error = llm.diagnose_ads_from_context(
            ads_ai_context,
            temperature=temp,
            max_tokens=max_tok,
        )

        if not success:
            result["error"] = error
            # 回退到模板
            diagnosis = _template_diagnosis(ads_ai_context)
            result["mode"] = "template"
        else:
            result["mode"] = "ai"

        result["success"] = True
        result["ai_diagnosis"] = diagnosis

        # ---- 写入审批中心 ----
        if progress_callback:
            progress_callback("写入审批中心", 3, 3)

        approval_count = _push_to_approval_center(diagnosis)
        result["pending_approvals"] = approval_count

        # ---- 保存结果文件 ----
        result["saved_path"] = _save_ai_result(diagnosis)

        if progress_callback:
            actions_count = len(diagnosis.get("actions", []))
            progress_callback("诊断完成", 3, 3,
                            f"生成 {actions_count} 条建议，{approval_count} 条待审批")

        return result

    except Exception as e:
        result["success"] = False
        result["error"] = str(e)
        return result


def _template_diagnosis(context: Dict[str, Any]) -> Dict[str, Any]:
    """无 AI 时的模板诊断回退"""
    summary = context.get("overall_summary", {})
    acos = summary.get("acos", 0)
    target_acos = context.get("business_context", {}).get("target_acos", 25)
    findings = context.get("rule_findings", {})

    waste_count = len(findings.get("waste_terms", []))
    high_acos_count = len(findings.get("high_acos_terms", []))
    potential_count = len(findings.get("potential_terms", []))

    if acos <= target_acos:
        health_score, status = 80, "盈利期"
    elif acos <= target_acos * 1.5:
        health_score, status = 60, "防守期"
    elif acos <= target_acos * 2:
        health_score, status = 40, "危险期"
    else:
        health_score, status = 20, "危险期"

    health_score = max(health_score - min(waste_count * 5, 20) - min(high_acos_count * 3, 15), 0)

    return {
        "summary": f"当前 ACoS {acos:.1f}%，目标 {target_acos}%（规则模板诊断）",
        "overall_judgement": {
            "health_score": health_score,
            "status": status,
            "main_issue": (f"发现 {waste_count} 个烧钱词，{high_acos_count} 个高 ACoS 词"
                           if waste_count or high_acos_count else "未发现严重问题"),
        },
        "key_findings": [],
        "actions": [],
        "do_not_touch": [],
        "watchlist": [],
        "boss_brief": (
            f"当前 ACoS {acos:.1f}%（目标 {target_acos}%），"
            f"发现 {waste_count} 个烧钱词和 {high_acos_count} 个高 ACoS 词，"
            f"{potential_count} 个潜力词。建议优先处理 P0 问题。"
        ) if waste_count or high_acos_count else f"当前 ACoS {acos:.1f}%，运营正常。",
        "_template_mode": True,
    }


def _push_to_approval_center(diagnosis: Dict[str, Any]) -> int:
    """将 requires_approval=true 的动作写入审批中心"""
    count = 0
    db = get_database()
    actions = diagnosis.get("actions", [])

    for action in actions:
        if not action.get("requires_approval", False):
            continue
        try:
            db.add_approval(
                source_agent=action.get("source", "AI广告分析师"),
                priority=action.get("priority", "P1"),
                action=action.get("recommendation", ""),
                target_object=action.get("object_name", ""),
                reasoning=action.get("reason", ""),
                risk_level=action.get("risk_level", "中"),
                estimated_impact=action.get("suggested_change", ""),
            )
            count += 1
        except Exception:
            pass
    return count


def _save_ai_result(diagnosis: Dict[str, Any]) -> str:
    """保存 AI 诊断结果到 outputs/ai_results/"""
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))
    output_dir = os.path.join(project_root, "outputs", "ai_results")
    os.makedirs(output_dir, exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(output_dir, f"ads_ai_result_{ts}.json")

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(diagnosis, f, indent=2, ensure_ascii=False)

    return filepath
