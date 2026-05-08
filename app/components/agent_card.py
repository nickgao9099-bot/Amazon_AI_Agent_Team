"""
Agent 卡片组件
显示单个 AI Agent 的状态信息
"""

import streamlit as st
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

from app.utils.constants import AgentStatus, Priority, RiskLevel


def render_agent_card(agent_status: Dict[str, Any], expanded: bool = False):
    """
    渲染 Agent 卡片
    
    Args:
        agent_status: Agent 状态字典
        expanded: 是否展开显示详情
    """
    agent_id = agent_status.get('agent_id', '')
    agent_name = agent_status.get('agent_name', 'Unknown')
    status = agent_status.get('status', AgentStatus.WAITING_DATA)
    current_task = agent_status.get('current_task', '')
    progress = agent_status.get('progress', 0)
    current_step = agent_status.get('current_step', '')
    
    # 解析 JSON 字段
    completed_steps = []
    findings = []
    errors = []
    
    try:
        completed_steps_str = agent_status.get('completed_steps', '[]')
        if isinstance(completed_steps_str, str):
            completed_steps = json.loads(completed_steps_str)
        elif isinstance(completed_steps_str, list):
            completed_steps = completed_steps_str
    except:
        completed_steps = []
    
    try:
        findings_str = agent_status.get('findings', '[]')
        if isinstance(findings_str, str):
            findings = json.loads(findings_str)
        elif isinstance(findings_str, list):
            findings = findings_str
    except:
        findings = []
    
    try:
        errors_str = agent_status.get('errors', '[]')
        if isinstance(errors_str, str):
            errors = json.loads(errors_str)
        elif isinstance(errors_str, list):
            errors = errors_str
    except:
        errors = []
    
    # 状态颜色
    status_colors = {
        AgentStatus.WAITING_DATA: ('等待数据', 'gray'),
        AgentStatus.IDLE: ('空闲', 'blue'),
        AgentStatus.RUNNING: ('运行中', 'orange'),
        AgentStatus.NEEDS_CONFIRMATION: ('需要确认', 'yellow'),
        AgentStatus.COMPLETED: ('已完成', 'green'),
        AgentStatus.ERROR: ('异常', 'red')
    }
    
    status_label, status_color = status_colors.get(status, ('未知', 'gray'))
    
    # Agent 图标
    agent_icons = {
        'ads_agent': '📊',
        'profit_agent': '💰',
        'director_agent': '🎯'
    }
    icon = agent_icons.get(agent_id, '🤖')
    
    # 渲染卡片
    with st.container():
        # 卡片头部
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.markdown(f"### {icon} {agent_name}")
        with col2:
            st.markdown(f"<span style='color: {status_color}; font-weight: bold;'>{status_label}</span>", unsafe_allow_html=True)
        
        # 当前任务
        if current_task:
            st.markdown(f"**当前任务**: {current_task}")
        
        # 进度条
        if status == AgentStatus.RUNNING:
            st.progress(progress / 100, text=f"进度: {progress}%")
        
        # 当前步骤
        if current_step:
            st.caption(f"📍 正在执行: {current_step}")
        
        # 展开详情
        if expanded:
            st.markdown("---")
            
            # 已完成步骤
            if completed_steps:
                st.markdown("**已完成步骤:**")
                for step in completed_steps:
                    st.markdown(f"- ✅ {step}")
            
            # 初步发现
            if findings:
                st.markdown("**初步发现:**")
                for finding in findings[-5:]:  # 只显示最近5条
                    st.markdown(f"- 📋 {finding}")
            
            # 错误信息
            if errors:
                st.markdown("**错误信息:**")
                for error in errors:
                    st.markdown(f"- ❌ {error}")
        
        # 最近更新时间
        last_updated = agent_status.get('last_updated', '')
        if last_updated:
            st.caption(f"🕐 最后更新: {last_updated}")
        
        st.markdown("---")


def render_agent_cards_grid(agents_status: List[Dict[str, Any]], columns: int = 3):
    """
    以网格形式渲染多个 Agent 卡片
    
    Args:
        agents_status: Agent 状态列表
        columns: 每行显示的列数
    """
    # 分成多行
    for i in range(0, len(agents_status), columns):
        row_agents = agents_status[i:i + columns]
        cols = st.columns(columns)
        
        for j, agent in enumerate(row_agents):
            with cols[j]:
                render_agent_card(agent)


def render_agent_status_badge(status: str) -> str:
    """
    获取状态徽章 HTML
    
    Args:
        status: 状态值
    
    Returns:
        HTML 字符串
    """
    colors = {
        AgentStatus.WAITING_DATA: '#6c757d',
        AgentStatus.IDLE: '#17a2b8',
        AgentStatus.RUNNING: '#fd7e14',
        AgentStatus.NEEDS_CONFIRMATION: '#ffc107',
        AgentStatus.COMPLETED: '#28a745',
        AgentStatus.ERROR: '#dc3545'
    }
    
    labels = {
        AgentStatus.WAITING_DATA: '等待数据',
        AgentStatus.IDLE: '空闲',
        AgentStatus.RUNNING: '运行中',
        AgentStatus.NEEDS_CONFIRMATION: '需要确认',
        AgentStatus.COMPLETED: '已完成',
        AgentStatus.ERROR: '异常'
    }
    
    color = colors.get(status, '#6c757d')
    label = labels.get(status, status)
    
    return f'<span style="background-color: {color}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px;">{label}</span>'


def render_priority_badge(priority: str) -> str:
    """
    获取优先级徽章
    
    Args:
        priority: P0/P1/P2
    
    Returns:
        HTML 字符串
    """
    colors = {
        'P0': '#dc3545',
        'P1': '#fd7e14',
        'P2': '#28a745'
    }
    
    labels = {
        'P0': '🔴 P0 立即处理',
        'P1': '🟡 P1 尽快处理',
        'P2': '🟢 P2 观察'
    }
    
    color = colors.get(priority, '#6c757d')
    label = labels.get(priority, priority)
    
    return f'<span style="background-color: {color}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px;">{label}</span>'


def render_risk_badge(risk_level: str) -> str:
    """
    获取风险等级徽章
    
    Args:
        risk_level: 高/中/低
    
    Returns:
        HTML 字符串
    """
    colors = {
        '高': '#dc3545',
        '中': '#fd7e14',
        '低': '#28a745'
    }
    
    icons = {
        '高': '🔴',
        '中': '🟡',
        '低': '🟢'
    }
    
    color = colors.get(risk_level, '#6c757d')
    icon = icons.get(risk_level, '')
    
    return f'<span style="background-color: {color}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px;">{icon} {risk_level}风险</span>'
