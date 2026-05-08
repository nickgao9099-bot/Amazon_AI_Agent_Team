"""
动作表格组件
显示广告建议和利润风险表格
"""

import streamlit as st
from typing import List, Dict, Any
import pandas as pd

from .agent_card import render_priority_badge, render_risk_badge


def render_recommendations_table(recommendations: List[Dict[str, Any]], show_all: bool = True):
    """
    渲染广告建议表格
    
    Args:
        recommendations: 建议列表
        show_all: 是否显示所有列
    """
    if not recommendations:
        st.info("暂无建议数据")
        return
    
    # 转换为 DataFrame
    data = []
    for rec in recommendations:
        row = {
            '优先级': rec.get('priority', 'P2'),
            '对象类型': rec.get('object_type', ''),
            '对象名称': truncate_text(rec.get('object_name', ''), 30),
            '发现的问题': truncate_text(rec.get('issue', ''), 40),
            '建议动作': rec.get('action', ''),
            '调整幅度': rec.get('adjustment', ''),
            '风险等级': rec.get('risk_level', '低'),
            '需确认': '是' if rec.get('needs_confirmation') else '否'
        }
        data.append(row)
    
    df = pd.DataFrame(data)
    
    # 添加样式
    def style_priority(val):
        colors = {'P0': '#dc3545', 'P1': '#fd7e14', 'P2': '#28a745'}
        return f'background-color: {colors.get(val, "#6c757d")}; color: white'
    
    # 显示
    st.dataframe(
        df.style.applymap(style_priority, subset=['优先级']),
        use_container_width=True,
        hide_index=True
    )


def render_profit_table(results: List[Dict[str, Any]]):
    """
    渲染利润风险表格
    
    Args:
        results: 利润分析结果
    """
    if not results:
        st.info("暂无利润数据")
        return
    
    data = []
    for result in results:
        row = {
            'SKU': truncate_text(result.get('sku', ''), 20),
            '售价': f"${result.get('selling_price', 0):.2f}",
            '毛利率': f"{result.get('margin_rate', 0):.1f}%",
            '当前ACoS': f"{result.get('current_acos', 0):.1f}%",
            '可承受ACoS': f"{result.get('affordable_acos', 0):.1f}%",
            '风险状态': result.get('risk_status', '安全'),
            '问题': truncate_text('; '.join(result.get('issues', [])), 30)
        }
        data.append(row)
    
    df = pd.DataFrame(data)
    
    # 风险状态颜色
    def style_risk(val):
        colors = {'高风险': '#dc3545', '中风险': '#fd7e14', '观察': '#ffc107', '安全': '#28a745'}
        return f'background-color: {colors.get(val, "#6c757d")}; color: white'
    
    st.dataframe(
        df.style.applymap(style_risk, subset=['风险状态']),
        use_container_width=True,
        hide_index=True
    )


def render_approval_table(approvals: List[Dict[str, Any]], enable_actions: bool = True):
    """
    渲染审批表格
    
    Args:
        approvals: 审批列表
        enable_actions: 是否启用操作按钮
    """
    if not approvals:
        st.info("暂无待审批事项")
        return
    
    for i, approval in enumerate(approvals):
        with st.container():
            col1, col2, col3 = st.columns([1, 4, 1])
            
            with col1:
                priority = approval.get('priority', 'P2')
                st.markdown(render_priority_badge(priority), unsafe_allow_html=True)
                risk = approval.get('risk_level', '低')
                st.markdown(render_risk_badge(risk), unsafe_allow_html=True)
            
            with col2:
                st.markdown(f"**{approval.get('action', 'N/A')}**")
                st.markdown(f"对象: {approval.get('target_object', '-')}")
                st.markdown(f"来源: {approval.get('source_agent', '-')}")
                if approval.get('reasoning'):
                    st.caption(f"依据: {truncate_text(approval.get('reasoning', ''), 60)}")
            
            with col3:
                status = approval.get('status', '待确认')
                
                if enable_actions:
                    if status == '待确认':
                        col_a, col_b = st.columns(2)
                        with col_a:
                            if st.button("✅", key=f"approve_{i}"):
                                # 处理批准
                                pass
                        with col_b:
                            if st.button("❌", key=f"reject_{i}"):
                                # 处理拒绝
                                pass
                        
                        if st.button("⏸️ 稍后", key=f"defer_{i}"):
                            # 处理推迟
                            pass
                    else:
                        st.markdown(f"**{status}**")
                        if approval.get('notes'):
                            st.caption(approval.get('notes'))
                else:
                    st.markdown(f"**{status}**")
            
            st.markdown("---")


def render_action_summary(recommendations: List[Dict[str, Any]]):
    """
    渲染动作汇总统计
    
    Args:
        recommendations: 建议列表
    """
    if not recommendations:
        return
    
    # 统计各优先级数量
    priority_counts = {'P0': 0, 'P1': 0, 'P2': 0}
    for rec in recommendations:
        p = rec.get('priority', 'P2')
        if p in priority_counts:
            priority_counts[p] += 1
    
    # 统计动作类型
    action_counts = {}
    for rec in recommendations:
        action = rec.get('action', '未知')
        action_counts[action] = action_counts.get(action, 0) + 1
    
    # 统计需确认数量
    need_confirm = sum(1 for rec in recommendations if rec.get('needs_confirmation'))
    
    # 显示
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("**优先级分布**")
        st.markdown(f"- 🔴 P0: {priority_counts['P0']} 项")
        st.markdown(f"- 🟡 P1: {priority_counts['P1']} 项")
        st.markdown(f"- 🟢 P2: {priority_counts['P2']} 项")
    
    with col2:
        st.markdown("**动作类型**")
        for action, count in sorted(action_counts.items(), key=lambda x: -x[1])[:5]:
            st.markdown(f"- {action}: {count}")
    
    with col3:
        st.markdown("**审批状态**")
        st.markdown(f"- 需确认: {need_confirm}")
        st.markdown(f"- 可直接执行: {len(recommendations) - need_confirm}")


def truncate_text(text: str, max_length: int = 50) -> str:
    """截断文本"""
    if not text:
        return ''
    if len(text) <= max_length:
        return text
    return text[:max_length] + '...'


def render_filter_controls():
    """渲染筛选控件"""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        priority_filter = st.multiselect(
            "优先级",
            options=['P0', 'P1', 'P2'],
            default=['P0', 'P1', 'P2']
        )
    
    with col2:
        action_filter = st.multiselect(
            "动作类型",
            options=['暂停', '降低竞价', '提高竞价', '观察', '加入 Exact', '否定'],
            default=['暂停', '降低竞价', '提高竞价', '观察']
        )
    
    with col3:
        risk_filter = st.multiselect(
            "风险等级",
            options=['高', '中', '低'],
            default=['高', '中', '低']
        )
    
    return priority_filter, action_filter, risk_filter


def filter_recommendations(
    recommendations: List[Dict[str, Any]],
    priority_filter: List[str] = None,
    action_filter: List[str] = None,
    risk_filter: List[str] = None
) -> List[Dict[str, Any]]:
    """
    筛选建议列表
    
    Args:
        recommendations: 原始建议列表
        priority_filter: 优先级筛选
        action_filter: 动作类型筛选
        risk_filter: 风险等级筛选
    
    Returns:
        筛选后的列表
    """
    if priority_filter is None:
        priority_filter = ['P0', 'P1', 'P2']
    if action_filter is None:
        action_filter = ['暂停', '降低竞价', '提高竞价', '观察']
    if risk_filter is None:
        risk_filter = ['高', '中', '低']
    
    filtered = []
    for rec in recommendations:
        # 优先级筛选
        if rec.get('priority') not in priority_filter:
            continue
        
        # 动作类型筛选
        action = rec.get('action', '')
        if not any(a in action for a in action_filter):
            continue
        
        # 风险等级筛选
        if rec.get('risk_level') not in risk_filter:
            continue
        
        filtered.append(rec)
    
    return filtered
