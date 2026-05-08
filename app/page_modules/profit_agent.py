"""
利润风控员 Agent 页面
上传 SKU 成本表，执行利润分析，查看风险评估
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..agents.profit_agent import ProfitAgent
from ..services.database import get_database
from ..services.report_generator import get_report_generator
from ..components.agent_card import render_agent_card
from ..components.action_table import render_profit_table
from ..utils.constants import DefaultConfig


def render_profit_agent_page():
    """渲染利润风控员页面"""
    
    # 初始化 session state
    if 'sku_data' not in st.session_state:
        st.session_state.sku_data = None
    if 'profit_results' not in st.session_state:
        st.session_state.profit_results = None
    if 'profit_summary' not in st.session_state:
        st.session_state.profit_summary = None
    
    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #28a745;">💰 利润风控员 Agent</h2>
        <p style="color: #6c757d;">上传 SKU 成本表，AI 评估广告利润风险</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 初始化 Agent
    profit_agent = ProfitAgent()
    db = get_database()
    
    # ==================== Agent 状态 ====================
    agent_status = profit_agent.get_status()
    col1, col2 = st.columns([3, 1])
    
    with col1:
        render_agent_card(agent_status, expanded=True)
    with col2:
        if st.button("🔄 刷新状态"):
            st.rerun()
        
        if st.button("🔴 重置 Agent"):
            profit_agent.reset()
            st.session_state.sku_data = None
            st.session_state.profit_results = None
            st.session_state.profit_summary = None
            st.rerun()
    
    st.markdown("---")
    
    # ==================== 文件上传 ====================
    st.markdown("### 📤 上传 SKU 成本表")
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        sku_file = st.file_uploader(
            "上传 SKU 成本表 (CSV/XLSX)",
            type=['csv', 'xlsx', 'xls'],
            help="成本表应包含以下字段：\n- SKU\n- 售价 (Selling Price)\n- 产品成本 (Product Cost)\n- FBA 费用\n- 推荐费\n- 头程运费\n- 其他费用"
        )
    
    with col2:
        safe_margin = st.number_input(
            "安全毛利率 (%)",
            value=DefaultConfig.DEFAULT_SAFE_MARGIN,
            min_value=0.0,
            max_value=50.0,
            step=1.0,
            help="预留的安全利润空间"
        )
    
    with col3:
        target_acos = st.number_input(
            "目标 ACoS (%)",
            value=DefaultConfig.DEFAULT_TARGET_ACOS,
            min_value=0.0,
            max_value=100.0,
            step=1.0
        )
    
    # ==================== 可选：上传广告数据 ====================
    with st.expander("📊 可选：同时上传广告数据（用于交叉分析）"):
        ad_file = st.file_uploader(
            "上传广告报表（用于关联 SKU 广告表现）",
            type=['csv', 'xlsx', 'xls'],
            key="ad_file_for_profit"
        )
        
        if ad_file:
            try:
                if ad_file.name.endswith('.csv'):
                    ad_df = pd.read_csv(ad_file)
                else:
                    ad_df = pd.read_excel(ad_file)
                st.session_state.profit_ad_data = ad_df
                st.success(f"✅ 已加载广告数据: {len(ad_df)} 行")
            except Exception as e:
                st.error(f"❌ 加载广告数据失败: {str(e)}")
                st.session_state.profit_ad_data = None
    
    # ==================== 执行分析 ====================
    if sku_file and st.button("🔍 开始分析", type="primary", use_container_width=True):
        
        try:
            # 加载 SKU 数据
            if sku_file.name.endswith('.csv'):
                sku_df = pd.read_csv(sku_file)
            else:
                sku_df = pd.read_excel(sku_file)
            
            st.success(f"✅ 已加载 SKU 成本表: {len(sku_df)} 个 SKU")
            
            # 显示数据预览
            with st.expander("📋 数据预览"):
                st.dataframe(sku_df.head(10), use_container_width=True)
                st.caption(f"共 {len(sku_df)} 个 SKU")
            
            st.session_state.sku_data = sku_df
            
            # 获取广告数据（如果已上传）
            ad_data = st.session_state.get('profit_ad_data', None)
            
            # 执行分析
            with st.spinner("💰 利润风控员工作中..."):
                results = profit_agent.run(
                    sku_data=sku_df,
                    ad_data=ad_data,
                    safe_margin=safe_margin,
                    target_acos=target_acos
                )
            
            if results.get('success'):
                st.session_state.profit_results = results.get('results', [])
                st.session_state.profit_summary = results.get('summary', {})
                
                st.success("✅ 分析完成！")
                
                # 显示发现
                findings = results.get('findings', [])
                if findings:
                    st.markdown("### 📋 分析发现")
                    for finding in findings:
                        st.markdown(f"- {finding}")
            else:
                st.error(f"❌ 分析失败: {results.get('error', '未知错误')}")
        
        except Exception as e:
            st.error(f"❌ 处理失败: {str(e)}")
    
    # ==================== 分析结果 ====================
    if st.session_state.profit_results:
        st.markdown("---")
        st.markdown("### 💰 利润风险分析结果")
        
        # 汇总统计
        summary = st.session_state.profit_summary
        if summary:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("分析 SKU", summary.get('total_skus', 0))
            with col2:
                high_risk = summary.get('high_risk_count', 0)
                st.metric("高风险", high_risk, delta="⚠️" if high_risk > 0 else None)
            with col3:
                medium_risk = summary.get('medium_risk_count', 0)
                st.metric("中风险", medium_risk)
            with col4:
                st.metric("平均毛利率", f"{summary.get('avg_margin', 0):.1f}%")
        
        # 风险分布
        st.markdown("#### 风险分布")
        results = st.session_state.profit_results
        
        high_risk = [r for r in results if r.get('risk_level') == '高']
        medium_risk = [r for r in results if r.get('risk_level') == '中']
        low_risk = [r for r in results if r.get('risk_level') == '低']
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f"""
            <div style="background-color: #dc3545; color: white; padding: 15px; border-radius: 10px; text-align: center;">
                <div style="font-size: 24px; font-weight: bold;">{len(high_risk)}</div>
                <div>🔴 高风险 SKU</div>
            </div>
            """, unsafe_allow_html=True)
        with col2:
            st.markdown(f"""
            <div style="background-color: #fd7e14; color: white; padding: 15px; border-radius: 10px; text-align: center;">
                <div style="font-size: 24px; font-weight: bold;">{len(medium_risk)}</div>
                <div>🟡 中风险 SKU</div>
            </div>
            """, unsafe_allow_html=True)
        with col3:
            st.markdown(f"""
            <div style="background-color: #28a745; color: white; padding: 15px; border-radius: 10px; text-align: center;">
                <div style="font-size: 24px; font-weight: bold;">{len(low_risk)}</div>
                <div>🟢 安全 SKU</div>
            </div>
            """, unsafe_allow_html=True)
        
        # 详细表格
        st.markdown("#### SKU 详细分析")
        render_profit_table(results)
        
        # 高风险详情
        if high_risk:
            st.markdown("#### 🚨 高风险 SKU 详情")
            for result in high_risk:
                with st.expander(f"⚠️ {result.get('sku', 'Unknown')}"):
                    st.markdown(f"**售价**: ${result.get('selling_price', 0):.2f}")
                    st.markdown(f"**毛利率**: {result.get('margin_rate', 0):.1f}%")
                    st.markdown(f"**当前 ACoS**: {result.get('current_acos', 0):.1f}%")
                    st.markdown(f"**可承受 ACoS**: {result.get('affordable_acos', 0):.1f}%")
                    st.markdown(f"**问题**: {'; '.join(result.get('issues', []))}")
                    st.markdown(f"**建议**: {'; '.join(result.get('recommendations', []))}")
        
        # ==================== 导出报告 ====================
        st.markdown("---")
        st.markdown("### 📥 导出报告")
        
        if st.button("📊 导出利润分析报告", use_container_width=True):
            try:
                report_gen = get_report_generator()
                file_path, file_name = report_gen.generate_profit_report(
                    sku_data=results
                )
                
                st.success(f"✅ 报告已保存: {file_name}")
                
                with open(file_path, 'rb') as f:
                    st.download_button(
                        label="⬇️ 下载 Excel 文件",
                        data=f,
                        file_name=file_name,
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                    )
            except Exception as e:
                st.error(f"❌ 导出失败: {str(e)}")
    
    # ==================== 历史日志 ====================
    st.markdown("---")
    st.markdown("### 📝 执行日志")
    
    logs = db.get_task_logs(agent_id='profit_agent', limit=20)
    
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
