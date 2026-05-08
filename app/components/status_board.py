"""
状态看板组件
显示仪表盘汇总信息
"""

import streamlit as st
from typing import Dict, Any, List
import pandas as pd

from app.services.database import get_database
from .agent_card import render_agent_status_badge


def render_dashboard_stats(stats: Dict[str, Any]):
    """
    渲染今日总览统计卡片
    
    Args:
        stats: 统计数据字典
    """
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        render_stat_card(
            title="今日任务数",
            value=stats.get('today_tasks', 0),
            icon="📋",
            color="blue"
        )
    
    with col2:
        render_stat_card(
            title="发现问题",
            value=stats.get('issues_found', 0),
            icon="⚠️",
            color="orange"
        )
    
    with col3:
        render_stat_card(
            title="待审批",
            value=stats.get('pending_approvals', 0),
            icon="📝",
            color="yellow"
        )
    
    with col4:
        render_stat_card(
            title="已生成报告",
            value=stats.get('today_reports', 0),
            icon="📊",
            color="green"
        )


def render_stat_card(title: str, value: Any, icon: str = "", color: str = "blue"):
    """
    渲染单个统计卡片
    
    Args:
        title: 标题
        value: 数值
        icon: 图标
        color: 颜色
    """
    color_map = {
        'blue': '#1f77b4',
        'orange': '#fd7e14',
        'yellow': '#ffc107',
        'green': '#28a745',
        'red': '#dc3545'
    }
    
    bg_color = color_map.get(color, '#1f77b4')
    
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, {bg_color} 0%, {bg_color}99 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    ">
        <div style="font-size: 28px; margin-bottom: 5px;">{icon}</div>
        <div style="font-size: 32px; font-weight: bold;">{value}</div>
        <div style="font-size: 14px; opacity: 0.9;">{title}</div>
    </div>
    """, unsafe_allow_html=True)


def render_ads_summary(summary: Dict[str, Any]):
    """
    渲染广告汇总信息
    
    Args:
        summary: 广告汇总数据
    """
    st.markdown("### 📊 广告概况")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="总 Campaign",
            value=summary.get('total_campaigns', 0)
        )
    
    with col2:
        st.metric(
            label="总花费",
            value=f"${summary.get('total_spend', 0):,.2f}"
        )
    
    with col3:
        acos = summary.get('overall_acos', 0)
        st.metric(
            label="整体 ACoS",
            value=f"{acos:.1f}%"
        )
    
    with col4:
        roas = summary.get('overall_roas', 0)
        st.metric(
            label="整体 ROAS",
            value=f"{roas:.2f}x"
        )


def render_profit_summary(summary: Dict[str, Any]):
    """
    渲染利润汇总信息
    
    Args:
        summary: 利润汇总数据
    """
    st.markdown("### 💰 利润概况")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="分析 SKU",
            value=summary.get('total_skus', 0)
        )
    
    with col2:
        high_risk = summary.get('high_risk_count', 0)
        st.metric(
            label="高风险 SKU",
            value=high_risk,
            delta="需要关注" if high_risk > 0 else None
        )
    
    with col3:
        medium_risk = summary.get('medium_risk_count', 0)
        st.metric(
            label="中风险 SKU",
            value=medium_risk
        )
    
    with col4:
        avg_margin = summary.get('avg_margin', 0)
        st.metric(
            label="平均毛利率",
            value=f"{avg_margin:.1f}%"
        )


def render_agent_overview_table(agents_status: List[Dict[str, Any]]):
    """
    渲染 Agent 概览表格
    
    Args:
        agents_status: Agent 状态列表
    """
    data = []
    for agent in agents_status:
        data.append({
            'Agent': agent.get('agent_name', ''),
            '状态': agent.get('status', ''),
            '当前任务': agent.get('current_task', '-'),
            '进度': f"{agent.get('progress', 0)}%",
            '最后更新': agent.get('last_updated', '-')
        })
    
    if data:
        df = pd.DataFrame(data)
        st.dataframe(df, use_container_width=True, hide_index=True)


def render_quick_actions():
    """渲染快捷操作按钮"""
    st.markdown("### ⚡ 快捷操作")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("📤 上传广告报表", use_container_width=True):
            st.session_state['current_page'] = '广告分析师'
            st.rerun()
    
    with col2:
        if st.button("📋 查看待审批", use_container_width=True):
            st.session_state['current_page'] = '审批中心'
            st.rerun()
    
    with col3:
        if st.button("📊 生成简报", use_container_width=True):
            st.session_state['current_page'] = '运营总参谋'
            st.rerun()


def render_recent_activity(db: 'DatabaseService', limit: int = 10):
    """
    渲染最近活动日志
    
    Args:
        db: 数据库服务实例
        limit: 显示数量
    """
    st.markdown("### 📝 最近活动")
    
    logs = db.get_task_logs(limit=limit)
    
    if logs:
        for log in logs:
            timestamp = log.get('timestamp', '')[:16]  # 只显示到分钟
            agent = log.get('agent_id', '')
            task = log.get('task', '')
            status = log.get('status', '')
            
            # 状态图标
            status_icons = {
                'completed': '✅',
                'running': '🔄',
                'error': '❌',
                'needs_confirmation': '⚠️',
                'loaded': '📥'
            }
            icon = status_icons.get(status, '📌')
            
            st.markdown(f"{icon} **{timestamp}** - {agent}: {task}")
    else:
        st.info("暂无活动记录")
