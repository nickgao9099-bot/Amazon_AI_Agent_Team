"""
任务日志组件
显示任务执行日志
"""

import streamlit as st
from typing import List, Dict, Any
from datetime import datetime
import pandas as pd


def render_task_log_table(logs: List[Dict[str, Any]], max_rows: int = 50):
    """
    渲染任务日志表格
    
    Args:
        logs: 日志列表
        max_rows: 最大显示行数
    """
    if not logs:
        st.info("暂无日志记录")
        return
    
    # 转换为 DataFrame 显示
    data = []
    for log in logs[:max_rows]:
        data.append({
            '时间': log.get('timestamp', '')[:16],
            'Agent': log.get('agent_id', ''),
            '任务': log.get('task', ''),
            '步骤': log.get('step', '-'),
            '状态': log.get('status', ''),
            '说明': log.get('description', '-')
        })
    
    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_task_log_stream(logs: List[Dict[str, Any]], max_display: int = 10):
    """
    以流式方式渲染任务日志
    
    Args:
        logs: 日志列表
        max_display: 最大显示数
    """
    if not logs:
        return
    
    # 只显示最近的日志
    recent_logs = logs[:max_display]
    
    for log in recent_logs:
        timestamp = log.get('timestamp', '')
        task = log.get('task', '')
        status = log.get('status', '')
        description = log.get('description', '')
        
        # 状态图标
        status_icons = {
            'completed': '✅',
            'running': '🔄',
            'error': '❌',
            'needs_confirmation': '⚠️',
            'loaded': '📥',
            'reset': '🔁'
        }
        icon = status_icons.get(status, '📌')
        
        # 格式化时间
        time_str = timestamp[11:16] if len(timestamp) > 16 else timestamp
        
        col1, col2 = st.columns([1, 5])
        with col1:
            st.markdown(f"**{time_str}**")
        with col2:
            msg = f"{icon} {task}"
            if description:
                msg += f": {description}"
            st.markdown(msg)


def render_step_indicator(steps: List[Dict[str, str]], current_step: str = None, completed_steps: List[str] = None):
    """
    渲染步骤指示器
    
    Args:
        steps: 步骤列表
        current_step: 当前步骤 ID
        completed_steps: 已完成步骤 ID 列表
    """
    if completed_steps is None:
        completed_steps = []
    
    # 创建水平步骤条
    step_html = '<div style="display: flex; justify-content: space-between; align-items: center; margin: 20px 0;">'
    
    for i, step in enumerate(steps):
        step_id = step.get('id', '')
        
        if step_id in completed_steps:
            # 已完成
            color = '#28a745'
            icon = '✓'
        elif step_id == current_step:
            # 当前步骤
            color = '#fd7e14'
            icon = '●'
        else:
            # 未完成
            color = '#6c757d'
            icon = '○'
        
        step_name = step.get('name', '')
        
        step_html += f'''
        <div style="text-align: center; flex: 1;">
            <div style="
                width: 30px;
                height: 30px;
                border-radius: 50%;
                background-color: {color};
                color: white;
                display: flex;
                align-items: center;
                justify-content: center;
                margin: 0 auto 5px;
                font-weight: bold;
            ">{icon}</div>
            <div style="font-size: 12px; color: {color};">{step_name}</div>
        </div>
        '''
        
        # 添加连接线（除最后一个）
        if i < len(steps) - 1:
            line_color = '#28a745' if step_id in completed_steps else '#e9ecef'
            step_html += f'<div style="flex: 1; height: 2px; background-color: {line_color}; margin: 0 5px; align-self: flex-start; margin-top: 14px;"></div>'
    
    step_html += '</div>'
    
    st.markdown(step_html, unsafe_allow_html=True)


def render_log_filter():
    """渲染日志筛选控件"""
    col1, col2, col3 = st.columns(3)
    
    with col1:
        agent_filter = st.selectbox(
            "筛选 Agent",
            options=['全部', 'ads_agent', 'profit_agent', 'director_agent'],
            index=0
        )
    
    with col2:
        status_filter = st.selectbox(
            "筛选状态",
            options=['全部', 'completed', 'running', 'error', 'needs_confirmation'],
            index=0
        )
    
    with col3:
        limit = st.selectbox(
            "显示数量",
            options=[10, 20, 50, 100],
            index=1
        )
    
    return agent_filter, status_filter, limit


def render_log_entry(log: Dict[str, Any]) -> str:
    """
    渲染单个日志条目
    
    Args:
        log: 日志字典
    
    Returns:
        格式化的日志字符串
    """
    timestamp = log.get('timestamp', '')
    time_str = timestamp[11:16] if len(timestamp) > 16 else timestamp
    
    agent = log.get('agent_id', '')
    task = log.get('task', '')
    status = log.get('status', '')
    description = log.get('description', '')
    error = log.get('error_message', '')
    
    # 状态图标
    status_icons = {
        'completed': '✅',
        'running': '🔄',
        'error': '❌',
        'needs_confirmation': '⚠️',
        'loaded': '📥',
        'reset': '🔁'
    }
    icon = status_icons.get(status, '📌')
    
    entry = f"**{time_str}** {icon} [{agent}] {task}"
    
    if description:
        entry += f"\n: {description}"
    
    if error:
        entry += f"\n:red[错误: {error}]"
    
    return entry
