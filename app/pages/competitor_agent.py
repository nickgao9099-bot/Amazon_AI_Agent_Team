"""
竞品情报员 Agent 页面
上传竞品数据，执行竞争分析，查看策略建议
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..agents.competitor_agent import CompetitorAgent
from ..services.database import get_database
from ..components.agent_card import render_agent_card


def render_competitor_agent_page():
    """渲染竞品情报员页面"""

    # 初始化 session state
    if 'competitor_data' not in st.session_state:
        st.session_state.competitor_data = None
    if 'competitor_results' not in st.session_state:
        st.session_state.competitor_results = None

    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #e74c3c;">🔍 竞品情报员 Agent</h2>
        <p style="color: #6c757d;">上传竞品监控数据，AI 分析竞争格局并生成差异化策略</p>
    </div>
    """, unsafe_allow_html=True)

    # 初始化 Agent
    agent = CompetitorAgent()
    db = get_database()

    # ==================== Agent 状态 ====================
    agent_status = agent.get_status()
    col1, col2 = st.columns([3, 1])

    with col1:
        render_agent_card(agent_status, expanded=True)
    with col2:
        if st.button("🔄 刷新状态", key="comp_refresh"):
            st.rerun()

        if st.button("🔴 重置 Agent", key="comp_reset"):
            agent.reset()
            st.session_state.competitor_data = None
            st.session_state.competitor_results = None
            st.rerun()

    st.markdown("---")

    # ==================== 文件上传 ====================
    st.markdown("### 📤 上传竞品监控数据")

    uploaded_file = st.file_uploader(
        "上传竞品数据 (CSV/XLSX)",
        type=['csv', 'xlsx', 'xls'],
        help="数据应包含以下字段：\n- ASIN\n- competitor_asin (竞品ASIN)\n- competitor_price (竞品价格)\n- our_price (我们的价格)\n- rating (评分)\n- review_count (评论数)\n- bsr (Best Sellers Rank)\n- category (类目)"
    )

    our_asin = st.text_input("我们的 ASIN（可选）", placeholder="例如: B08N5WRWNW")

    # ==================== 执行分析 ====================
    if uploaded_file and st.button("🔍 开始分析", type="primary", use_container_width=True):
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)

            st.success(f"✅ 已加载竞品数据: {len(df)} 条记录")

            with st.expander("📋 数据预览"):
                st.dataframe(df.head(10), use_container_width=True)

            st.session_state.competitor_data = df

            with st.spinner("🔍 竞品情报员工作中..."):
                results = agent.run(data=df, our_asin=our_asin)

            if results.get('success'):
                st.session_state.competitor_results = results
                st.success("✅ 分析完成！")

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
    if st.session_state.competitor_results:
        st.markdown("---")
        st.markdown("### 📊 竞品分析结果")

        results = st.session_state.competitor_results
        summary = results.get('summary', {})

        # 汇总指标
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("监控竞品数", summary.get('total_competitors', 0))
        with col2:
            st.metric("价格变动", summary.get('price_changes', 0))
        with col3:
            st.metric("竞品平均评分", f"{summary.get('avg_competitor_rating', 0):.1f}")
        with col4:
            st.metric("策略建议", summary.get('strategies_count', 0))

        # 价格分析
        price_analysis = results.get('price_analysis', {})
        if price_analysis:
            with st.expander("💰 价格分析"):
                price_range = price_analysis.get('price_range', {})
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("最低价格", f"${price_range.get('min', 0):.2f}")
                with col2:
                    st.metric("平均价格", f"${price_range.get('avg', 0):.2f}")
                with col3:
                    st.metric("最高价格", f"${price_range.get('max', 0):.2f}")

                if 'competitors_higher' in price_analysis:
                    st.markdown(f"- 价格更高的竞品: **{price_analysis['competitors_higher']}** 个")
                    st.markdown(f"- 价格更低的竞品: **{price_analysis['competitors_lower']}** 个")
                    if price_analysis.get('avg_price_diff'):
                        st.markdown(f"- 平均价格差异: **${price_analysis['avg_price_diff']:.2f}**")

        # 特性对比
        feature_analysis = results.get('feature_analysis', {})
        if feature_analysis:
            with st.expander("🔧 特性对比"):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**我们的优势**")
                    for adv in feature_analysis.get('our_advantages', []):
                        st.markdown(f"✅ {adv}")
                with col2:
                    st.markdown("**我们的劣势**")
                    for dis in feature_analysis.get('our_disadvantages', []):
                        st.markdown(f"⚠️ {dis}")

        # 评分分析
        rating_analysis = results.get('rating_analysis', {})
        if rating_analysis:
            with st.expander("⭐ 评分分析"):
                st.metric("平均评分", f"{rating_analysis.get('avg_rating', 0):.1f}")
                if 'total_reviews' in rating_analysis:
                    st.markdown(f"- 竞品总评论数: **{int(rating_analysis['total_reviews'])}**")

        # 策略建议
        strategies = results.get('strategies', [])
        if strategies:
            st.markdown("### 🎯 差异化策略建议")
            for i, strategy in enumerate(strategies):
                priority_color = {'P0': '#dc3545', 'P1': '#fd7e14', 'P2': '#28a745'}
                color = priority_color.get(strategy.get('priority', 'P2'), '#6c757d')

                with st.container():
                    st.markdown(f"""
                    <div style="border-left: 4px solid {color}; padding: 12px 16px; margin: 8px 0; background: #f8f9fa; border-radius: 0 8px 8px 0;">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                            <span style="background: {color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">{strategy.get('priority', 'P2')}</span>
                            <span style="font-weight: 600; color: #333;">{strategy.get('title', '')}</span>
                        </div>
                        <p style="margin: 4px 0; color: #555; font-size: 14px;">{strategy.get('description', '')}</p>
                        <div style="display: flex; gap: 16px; margin-top: 8px; font-size: 13px;">
                            <span><b>行动:</b> {strategy.get('action', '')}</span>
                            <span><b>预期效果:</b> {strategy.get('expected_impact', '')}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    # ==================== 历史日志 ====================
    st.markdown("---")
    st.markdown("### 📝 执行日志")

    logs = db.get_task_logs(agent_id='competitor_agent', limit=20)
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
                'loaded': '📥'
            }
            icon = status_icons.get(status, '📌')
            st.markdown(f"{icon} **{timestamp}** - {task}" + (f": {description}" if description else ""))
    else:
        st.info("暂无执行日志")
