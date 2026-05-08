"""
审批中心页面
展示和管理所有待审批事项
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..services.database import get_database
from ..services.report_generator import get_report_generator
from ..components.agent_card import render_priority_badge, render_risk_badge


def render_approval_center_page():
    """渲染审批中心页面"""
    
    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #ffc107;">📋 审批中心</h2>
        <p style="color: #6c757d;">管理和审批 AI Agent 提交的高风险动作建议</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 获取数据库实例
    db = get_database()
    
    # ==================== 统计概览 ====================
    st.markdown("### 📊 审批概览")
    
    stats = db.get_approval_stats()
    total_pending = stats.get('待确认', 0)
    total_approved = stats.get('已同意', 0)
    total_rejected = stats.get('已拒绝', 0)
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("待确认", total_pending, delta="⚠️" if total_pending > 0 else None)
    with col2:
        st.metric("已同意", total_approved)
    with col3:
        st.metric("已拒绝", total_rejected)
    with col4:
        st.metric("总计", total_pending + total_approved + total_rejected)
    
    st.markdown("---")
    
    # ==================== 标签页 ====================
    tab1, tab2, tab3 = st.tabs(["📝 待确认", "✅ 已处理", "📊 历史统计"])
    
    with tab1:
        render_pending_approvals(db)
    
    with tab2:
        render_processed_approvals(db)
    
    with tab3:
        render_approval_statistics(db)
    
    # ==================== 导出 ====================
    st.markdown("---")
    st.markdown("### 📥 导出审批记录")
    
    if st.button("📊 导出审批报告", use_container_width=True):
        try:
            report_gen = get_report_generator()
            approvals = db.get_all_approvals(limit=500)
            
            if approvals:
                file_path, file_name = report_gen.generate_approval_report(approvals)
                
                st.success(f"✅ 报告已保存: {file_name}")
                
                with open(file_path, 'rb') as f:
                    st.download_button(
                        label="⬇️ 下载 Excel",
                        data=f,
                        file_name=file_name,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
            else:
                st.info("暂无审批记录")
        except Exception as e:
            st.error(f"❌ 导出失败: {str(e)}")


def render_pending_approvals(db):
    """渲染待确认审批"""
    
    approvals = db.get_pending_approvals()
    
    if not approvals:
        st.info("🎉 暂无待确认事项")
        return
    
    st.markdown(f"#### 待确认事项 ({len(approvals)} 项)")
    
    for approval in approvals:
        with st.container():
            # 头部信息
            col1, col2, col3 = st.columns([1, 4, 1])
            
            with col1:
                # 优先级和风险
                priority = approval.get('priority', 'P2')
                risk = approval.get('risk_level', '低')
                st.markdown(render_priority_badge(priority), unsafe_allow_html=True)
                st.markdown(render_risk_badge(risk), unsafe_allow_html=True)
            
            with col2:
                # 详细信息
                action = approval.get('action', 'N/A')
                target = approval.get('target_object', '-')
                source = approval.get('source_agent', '-')
                reasoning = approval.get('reasoning', '')
                
                st.markdown(f"**{action}**")
                st.markdown(f"对象: `{target}`")
                st.markdown(f"来源: {source}")
                
                if reasoning:
                    st.caption(f"依据: {reasoning[:80]}{'...' if len(reasoning) > 80 else ''}")
            
            with col3:
                # 操作按钮
                st.caption(f"创建: {approval.get('created_at', '')[:10]}")
                
                # 批准按钮
                if st.button("✅ 同意", key=f"approve_{approval['id']}", use_container_width=True):
                    db.update_approval_status(approval['id'], '已同意')
                    st.success("已标记为同意")
                    st.rerun()
                
                # 拒绝按钮
                if st.button("❌ 拒绝", key=f"reject_{approval['id']}", use_container_width=True):
                    db.update_approval_status(approval['id'], '已拒绝')
                    st.success("已标记为拒绝")
                    st.rerun()
                
                # 推迟按钮
                if st.button("⏸️ 稍后", key=f"defer_{approval['id']}", use_container_width=True):
                    db.update_approval_status(approval['id'], '稍后处理')
                    st.info("已标记为稍后处理")
                    st.rerun()
                
                # 交给运营按钮
                if st.button("👔 交给运营", key=f"delegate_{approval['id']}", use_container_width=True):
                    db.update_approval_status(approval['id'], '交给运营执行')
                    st.info("已标记为交给运营执行")
                    st.rerun()
            
            st.markdown("---")


def render_processed_approvals(db):
    """渲染已处理的审批"""
    
    all_approvals = db.get_all_approvals(limit=100)
    processed = [a for a in all_approvals if a.get('status') != '待确认']
    
    if not processed:
        st.info("暂无已处理的审批记录")
        return
    
    st.markdown(f"#### 已处理事项 ({len(processed)} 项)")
    
    # 显示表格
    data = []
    for approval in processed:
        data.append({
            '时间': approval.get('created_at', '')[:10],
            '动作': approval.get('action', ''),
            '对象': approval.get('target_object', ''),
            '优先级': approval.get('priority', ''),
            '状态': approval.get('status', ''),
            '备注': approval.get('notes', '-')
        })
    
    df = pd.DataFrame(data)
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_approval_statistics(db):
    """渲染审批统计"""
    
    all_approvals = db.get_all_approvals(limit=500)
    
    if not all_approvals:
        st.info("暂无审批数据")
        return
    
    # 按状态统计
    status_counts = {}
    for approval in all_approvals:
        status = approval.get('status', '未知')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    st.markdown("#### 按状态分布")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    statuses = ['待确认', '已同意', '已拒绝', '稍后处理', '交给运营执行']
    cols = [col1, col2, col3, col4, col5]
    
    for status, col in zip(statuses, cols):
        count = status_counts.get(status, 0)
        colors = {
            '待确认': '#ffc107',
            '已同意': '#28a745',
            '已拒绝': '#dc3545',
            '稍后处理': '#17a2b8',
            '交给运营执行': '#6f42c1'
        }
        color = colors.get(status, '#6c757d')
        
        with col:
            st.markdown(f"""
            <div style="background-color: {color}; color: white; padding: 15px; border-radius: 10px; text-align: center;">
                <div style="font-size: 24px; font-weight: bold;">{count}</div>
                <div>{status}</div>
            </div>
            """, unsafe_allow_html=True)
    
    # 按来源统计
    st.markdown("#### 按来源 Agent 分布")
    
    source_counts = {}
    for approval in all_approvals:
        source = approval.get('source_agent', '未知')
        source_counts[source] = source_counts.get(source, 0) + 1
    
    if source_counts:
        for source, count in source_counts.items():
            st.markdown(f"- {source}: {count} 项")
    
    # 按优先级统计
    st.markdown("#### 按优先级分布")
    
    priority_counts = {'P0': 0, 'P1': 0, 'P2': 0}
    for approval in all_approvals:
        priority = approval.get('priority', 'P2')
        if priority in priority_counts:
            priority_counts[priority] += 1
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"🔴 P0: {priority_counts['P0']} 项")
    with col2:
        st.markdown(f"🟡 P1: {priority_counts['P1']} 项")
    with col3:
        st.markdown(f"🟢 P2: {priority_counts['P2']} 项")
