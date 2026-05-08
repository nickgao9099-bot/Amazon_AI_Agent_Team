"""
运营总参谋 Agent 页面
汇总各 Agent 结果，生成老板简报
"""

import streamlit as st
from datetime import datetime

from ..agents.director_agent import DirectorAgent
from ..services.database import get_database
from ..services.report_generator import get_report_generator


def render_director_agent_page():
    """渲染运营总参谋页面"""
    
    # 初始化 session state
    if 'briefing_content' not in st.session_state:
        st.session_state.briefing_content = None
    if 'briefing_results' not in st.session_state:
        st.session_state.briefing_results = None
    
    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #6f42c1;">🎯 运营总参谋 Agent</h2>
        <p style="color: #6c757d;">汇总 AI 团队分析结果，生成老板简报</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 初始化 Agent
    director_agent = DirectorAgent()
    db = get_database()
    
    # ==================== Agent 状态 ====================
    agent_status = director_agent.get_status()
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown(f"### 🎯 {agent_status.get('agent_name', '运营总参谋')}")
        st.markdown(f"**状态**: {agent_status.get('status', '等待数据')}")
        if agent_status.get('current_task'):
            st.markdown(f"**当前任务**: {agent_status.get('current_task')}")
    with col2:
        if st.button("🔄 刷新状态"):
            st.rerun()
    
    st.markdown("---")
    
    # ==================== 获取各 Agent 结果 ====================
    st.markdown("### 📊 数据汇总")
    
    # 获取广告分析结果（从 session state）
    ads_summary = st.session_state.get('ads_summary', {})
    ads_recommendations = st.session_state.get('ads_results', [])
    
    # 获取利润分析结果（从 session state）
    profit_summary = st.session_state.get('profit_summary', {})
    profit_results = st.session_state.get('profit_results', [])
    
    # 显示数据状态
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📊 广告分析数据")
        if ads_summary:
            st.success(f"✅ 已加载 - {ads_summary.get('total_campaigns', 0)} 个 Campaign")
            st.markdown(f"- 总花费: ${ads_summary.get('total_spend', 0):,.2f}")
            st.markdown(f"- 整体 ACoS: {ads_summary.get('overall_acos', 0):.1f}%")
            st.markdown(f"- 建议数: {len(ads_recommendations)} 条")
        else:
            st.info("⚠️ 暂无广告分析数据")
            st.markdown("请先在「广告分析师」页面完成分析")
    
    with col2:
        st.markdown("#### 💰 利润分析数据")
        if profit_summary:
            st.success(f"✅ 已加载 - {profit_summary.get('total_skus', 0)} 个 SKU")
            st.markdown(f"- 高风险: {profit_summary.get('high_risk_count', 0)} 个")
            st.markdown(f"- 中风险: {profit_summary.get('medium_risk_count', 0)} 个")
            st.markdown(f"- 平均毛利率: {profit_summary.get('avg_margin', 0):.1f}%")
        else:
            st.info("⚠️ 暂无利润分析数据")
            st.markdown("请先在「利润风控员」页面完成分析")
    
    # ==================== 生成简报 ====================
    st.markdown("---")
    st.markdown("### 📝 生成老板简报")
    
    # 检查是否有数据
    has_data = ads_summary or profit_summary
    
    if not has_data:
        st.warning("⚠️ 请先完成广告分析或利润分析，再生成简报")
    else:
        if st.button("🚀 生成今日简报", type="primary", use_container_width=True):
            with st.spinner("🎯 运营总参谋正在汇总分析..."):
                results = director_agent.run(
                    ads_summary=ads_summary,
                    profit_summary=profit_summary,
                    ads_recommendations=ads_recommendations,
                    profit_results=profit_results
                )
            
            if results.get('success'):
                st.session_state.briefing_content = results.get('briefing', '')
                st.session_state.briefing_results = results
                
                st.success("✅ 简报生成完成！")
            else:
                st.error(f"❌ 生成失败: {results.get('error', '未知错误')}")
    
    # ==================== 显示简报 ====================
    if st.session_state.briefing_content:
        st.markdown("---")
        st.markdown("### 📄 今日运营简报")
        
        # 简报内容
        st.markdown(st.session_state.briefing_content)
        
        # ==================== 导出选项 ====================
        st.markdown("---")
        st.markdown("### 📥 导出简报")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # 下载 Markdown
            if st.button("📝 导出 Markdown", use_container_width=True):
                md_content = st.session_state.briefing_content
                st.download_button(
                    label="⬇️ 下载 MD 文件",
                    data=md_content,
                    file_name=f"daily_report_{datetime.now().strftime('%Y%m%d')}.md",
                    mime="text/markdown"
                )
        
        with col2:
            # 导出综合 Excel
            if st.button("📊 导出综合 Excel", use_container_width=True):
                try:
                    report_gen = get_report_generator()
                    
                    file_path, file_name = report_gen.export_combined_report(
                        ads_data=st.session_state.get('ads_data'),
                        ads_recommendations=ads_recommendations,
                        sku_data=profit_results,
                        approvals=db.get_pending_approvals(),
                        summary=ads_summary
                    )
                    
                    st.success(f"✅ 报告已保存: {file_name}")
                    
                    with open(file_path, 'rb') as f:
                        st.download_button(
                            label="⬇️ 下载 Excel",
                            data=f,
                            file_name=file_name,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                except Exception as e:
                    st.error(f"❌ 导出失败: {str(e)}")
        
        with col3:
            # 一键全部导出
            if st.button("📦 一键导出全部", use_container_width=True):
                with st.spinner("正在导出..."):
                    try:
                        report_gen = get_report_generator()
                        
                        # 导出简报
                        md_file, md_name = report_gen.generate_daily_briefing(
                            st.session_state.briefing_content
                        )
                        
                        # 导出广告报告
                        if st.session_state.get('ads_data') is not None:
                            ads_file, ads_name = report_gen.generate_ads_report(
                                data=st.session_state.ads_data,
                                recommendations=ads_recommendations,
                                summary=ads_summary
                            )
                        
                        # 导出利润报告
                        if profit_results:
                            profit_file, profit_name = report_gen.generate_profit_report(
                                sku_data=profit_results
                            )
                        
                        st.success("✅ 所有报告已导出到 outputs 目录")
                    except Exception as e:
                        st.error(f"❌ 导出失败: {str(e)}")
    
    # ==================== 简报历史 ====================
    st.markdown("---")
    st.markdown("### 📚 历史简报")
    
    # 列出已生成的报告
    report_gen = get_report_generator()
    reports = report_gen.list_reports(report_type='daily_reports')
    
    if reports:
        for report in reports[:5]:
            with st.container():
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"📄 {report['name']}")
                    st.caption(f"大小: {report['size']/1024:.1f} KB | 修改: {report['modified']}")
                with col2:
                    try:
                        with open(report['path'], 'r', encoding='utf-8') as f:
                            content = f.read()
                        st.download_button(
                            label="⬇️",
                            data=content,
                            file_name=report['name'],
                            mime="text/markdown"
                        )
                    except:
                        pass
                st.markdown("---")
    else:
        st.info("暂无历史简报")
