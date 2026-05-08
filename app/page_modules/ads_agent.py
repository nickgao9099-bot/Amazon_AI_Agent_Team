"""
广告分析师 Agent 页面
上传广告报表，执行分析，查看建议
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..agents.ads_agent import AdsAgent
from ..services.database import get_database
from ..services.report_generator import get_report_generator
from ..components.agent_card import render_agent_card, render_agent_status_badge
from ..components.task_log import render_step_indicator
from ..components.action_table import render_recommendations_table, render_action_summary
from ..utils.constants import DefaultConfig


def render_ads_agent_page():
    """渲染广告分析师页面"""
    
    # 初始化 session state
    if 'ads_data' not in st.session_state:
        st.session_state.ads_data = None
    if 'ads_results' not in st.session_state:
        st.session_state.ads_results = None
    if 'ads_summary' not in st.session_state:
        st.session_state.ads_summary = None
    
    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #1f77b4;">📊 广告分析师 Agent</h2>
        <p style="color: #6c757d;">上传 Amazon 广告报表，AI 自动分析并生成优化建议</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 初始化 Agent
    ads_agent = AdsAgent()
    db = get_database()
    
    # ==================== Agent 状态 ====================
    agent_status = ads_agent.get_status()
    col1, col2 = st.columns([3, 1])
    
    with col1:
        render_agent_card(agent_status, expanded=True)
    with col2:
        # 手动刷新按钮
        if st.button("🔄 刷新状态"):
            st.rerun()
        
        # 重置按钮
        if st.button("🔴 重置 Agent"):
            ads_agent.reset()
            st.session_state.ads_data = None
            st.session_state.ads_results = None
            st.session_state.ads_summary = None
            st.rerun()
    
    st.markdown("---")
    
    # ==================== 文件上传 ====================
    st.markdown("### 📤 上传广告报表")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_files = st.file_uploader(
            "支持 CSV 或 XLSX 格式，可多选",
            type=['csv', 'xlsx', 'xls'],
            accept_multiple_files=True,
            help="支持以下报表类型：\n- Sponsored Products Search Term Report\n- Sponsored Products Campaign Report\n- Sponsored Products Targeting Report"
        )
    
    with col2:
        # 配置选项
        target_acos = st.number_input(
            "目标 ACoS (%)",
            value=DefaultConfig.DEFAULT_TARGET_ACOS,
            min_value=0.0,
            max_value=100.0,
            step=1.0,
            help="用于判断 ACoS 是否超标"
        )
    
    # ==================== 执行分析 ====================
    if uploaded_files and st.button("🚀 开始分析", type="primary", use_container_width=True):
        
        # 合并所有上传的文件
        all_data = []
        
        for uploaded_file in uploaded_files:
            try:
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                df['source_file'] = uploaded_file.name
                all_data.append(df)
                
                st.success(f"✅ 已加载: {uploaded_file.name} ({len(df)} 行)")
            except Exception as e:
                st.error(f"❌ 加载 {uploaded_file.name} 失败: {str(e)}")
        
        if all_data:
            # 合并数据
            combined_df = pd.concat(all_data, ignore_index=True)
            st.session_state.ads_data = combined_df
            
            # 显示数据预览
            with st.expander("📋 数据预览"):
                st.dataframe(combined_df.head(10), use_container_width=True)
                st.caption(f"共 {len(combined_df)} 行数据")
            
            # 执行分析
            with st.spinner("🤖 广告分析师工作中..."):
                results = ads_agent.run(data=combined_df, target_acos=target_acos)
            
            if results.get('success'):
                st.session_state.ads_results = results.get('recommendations', [])
                st.session_state.ads_summary = results.get('summary', {})
                
                st.success("✅ 分析完成！")
                
                # 显示发现
                findings = results.get('findings', [])
                if findings:
                    st.markdown("### 📋 分析发现")
                    for finding in findings:
                        st.markdown(f"- {finding}")
            else:
                st.error(f"❌ 分析失败: {results.get('error', '未知错误')}")
    
    # ==================== 分析结果 ====================
    if st.session_state.ads_results:
        st.markdown("---")
        st.markdown("### 📊 分析结果")
        
        # 汇总统计
        summary = st.session_state.ads_summary
        if summary:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("总 Campaign", summary.get('total_campaigns', 0))
            with col2:
                st.metric("总花费", f"${summary.get('total_spend', 0):,.2f}")
            with col3:
                st.metric("整体 ACoS", f"{summary.get('overall_acos', 0):.1f}%")
            with col4:
                st.metric("整体 ROAS", f"{summary.get('overall_roas', 0):.2f}x")
        
        # 动作汇总
        recommendations = st.session_state.ads_results
        st.markdown("#### 动作汇总")
        render_action_summary(recommendations)
        
        # 建议表格
        st.markdown("#### 详细建议")
        render_recommendations_table(recommendations)
        
        # ==================== 导出报告 ====================
        st.markdown("---")
        st.markdown("### 📥 导出报告")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📊 导出 Excel 报告", use_container_width=True):
                try:
                    report_gen = get_report_generator()
                    data = st.session_state.ads_data
                    results = st.session_state.ads_results
                    
                    file_path, file_name = report_gen.generate_ads_report(
                        data=data,
                        recommendations=results,
                        summary=summary
                    )
                    
                    st.success(f"✅ 报告已保存: {file_name}")
                    
                    # 提供下载链接
                    with open(file_path, 'rb') as f:
                        st.download_button(
                            label="⬇️ 下载 Excel 文件",
                            data=f,
                            file_name=file_name,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                except Exception as e:
                    st.error(f"❌ 导出失败: {str(e)}")
        
        with col2:
            # 导出原始数据
            if st.button("📋 导出原始数据 (CSV)", use_container_width=True):
                try:
                    data = st.session_state.ads_data
                    if data is not None:
                        csv = data.to_csv(index=False).encode('utf-8-sig')
                        st.download_button(
                            label="⬇️ 下载 CSV",
                            data=csv,
                            file_name=f"ads_data_{datetime.now().strftime('%Y%m%d')}.csv",
                            mime="text/csv"
                        )
                except Exception as e:
                    st.error(f"❌ 导出失败: {str(e)}")
    
    # ==================== 历史日志 ====================
    st.markdown("---")
    st.markdown("### 📝 执行日志")
    
    logs = db.get_task_logs(agent_id='ads_agent', limit=20)
    
    if logs:
        for log in logs[-10:]:
            timestamp = log.get('timestamp', '')[:16]
            task = log.get('task', '')
            status = log.get('status', '')
            description = log.get('description', '')
            
            status_icons = {
                'completed': '✅',
                'running': '🔄',
                'error': '❌',
                'needs_confirmation': '⚠️',
                'loaded': '📥'
            }
            icon = status_icons.get(status, '📌')
            
            st.markdown(f"{icon} **{timestamp}** - {task}" + (f": {description}" if description else ""))
    else:
        st.info("暂无执行日志")
