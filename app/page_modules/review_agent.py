"""
评论洞察员 Agent 页面
上传评论数据，执行情感分析，查看客户洞察
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..agents.review_agent import ReviewAgent
from ..services.database import get_database
from ..components.agent_card import render_agent_card


def render_review_agent_page():
    """渲染评论洞察员页面"""

    # 初始化 session state
    if 'review_data' not in st.session_state:
        st.session_state.review_data = None
    if 'review_results' not in st.session_state:
        st.session_state.review_results = None

    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #17a2b8;">💬 评论洞察员 Agent</h2>
        <p style="color: #6c757d;">上传评论数据，AI 分析客户反馈并生成改进建议</p>
    </div>
    """, unsafe_allow_html=True)

    # 初始化 Agent
    agent = ReviewAgent()
    db = get_database()

    # ==================== Agent 状态 ====================
    agent_status = agent.get_status()
    col1, col2 = st.columns([3, 1])

    with col1:
        render_agent_card(agent_status, expanded=True)
    with col2:
        if st.button("🔄 刷新状态", key="rev_refresh"):
            st.rerun()

        if st.button("🔴 重置 Agent", key="rev_reset"):
            agent.reset()
            st.session_state.review_data = None
            st.session_state.review_results = None
            st.rerun()

    st.markdown("---")

    # ==================== 文件上传 ====================
    st.markdown("### 📤 上传评论数据")

    uploaded_file = st.file_uploader(
        "上传评论数据 (CSV/XLSX)",
        type=['csv', 'xlsx', 'xls'],
        help="数据应包含以下字段：\n- asin\n- review_id\n- reviewer_name\n- rating (1-5星)\n- title (评论标题)\n- content (评论内容)\n- verified_purchase (0/1)\n- helpful_votes\n- review_date"
    )

    asin_input = st.text_input("指定 ASIN（可选）", placeholder="例如: B08N5WRWNW")

    # ==================== 执行分析 ====================
    if uploaded_file and st.button("🔍 开始分析", type="primary", use_container_width=True):
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)

            st.success(f"✅ 已加载评论数据: {len(df)} 条评论")

            with st.expander("📋 数据预览"):
                st.dataframe(df.head(10), use_container_width=True)

            st.session_state.review_data = df

            with st.spinner("💬 评论洞察员工作中..."):
                results = agent.run(data=df, asin=asin_input if asin_input else None)

            if results.get('success'):
                st.session_state.review_results = results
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
    if st.session_state.review_results:
        st.markdown("---")
        st.markdown("### 📊 评论洞察分析")

        results = st.session_state.review_results
        summary = results.get('summary', {})

        # 汇总指标
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("总评论数", summary.get('total_reviews', 0))
        with col2:
            st.metric("平均评分", f"{summary.get('avg_rating', 0):.1f}")
        with col3:
            st.metric("预警数", summary.get('alerts_count', 0))
        with col4:
            st.metric("建议数", summary.get('suggestions_count', 0))

        # 情感分析
        sentiment = results.get('sentiment_stats', {})
        if sentiment:
            st.markdown("#### 😊 情感分析")
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"""
                <div style="text-align: center; padding: 20px; background: #d4edda; border-radius: 10px;">
                    <div style="font-size: 32px; font-weight: 700; color: #28a745;">{sentiment.get('positive', 0):.1f}%</div>
                    <div style="color: #155724;">正面评价</div>
                    <div style="font-size: 13px; color: #666;">{sentiment.get('positive_count', 0)} 条</div>
                </div>
                """, unsafe_allow_html=True)
            with col2:
                st.markdown(f"""
                <div style="text-align: center; padding: 20px; background: rgba(245, 158, 11, 0.1); border-radius: 10px;">
                    <div style="font-size: 32px; font-weight: 700; color: #ffc107;">{sentiment.get('neutral', 0):.1f}%</div>
                    <div style="color: #856404;">中性评价</div>
                    <div style="font-size: 13px; color: #666;">{sentiment.get('neutral_count', 0)} 条</div>
                </div>
                """, unsafe_allow_html=True)
            with col3:
                st.markdown(f"""
                <div style="text-align: center; padding: 20px; background: rgba(239, 68, 68, 0.12); border-radius: 10px;">
                    <div style="font-size: 32px; font-weight: 700; color: #dc3545;">{sentiment.get('negative', 0):.1f}%</div>
                    <div style="color: #721c24;">负面评价</div>
                    <div style="font-size: 13px; color: #666;">{sentiment.get('negative_count', 0)} 条</div>
                </div>
                """, unsafe_allow_html=True)

        # 差评预警
        alerts = results.get('alerts', [])
        if alerts:
            st.markdown("#### 🚨 差评预警")
            for alert in alerts:
                level_color = {'高': '#dc3545', '中': '#fd7e14', '低': '#ffc107'}
                color = level_color.get(alert.get('level', '低'), '#6c757d')

                st.markdown(f"""
                <div style="border-left: 3px solid {color}; padding: 12px 16px; margin: 8px 0; background: rgba(239, 68, 68, 0.08); border-radius: 0 8px 8px 0;">
                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                        <span style="background: {color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">{alert.get('level', '低')}优先级</span>
                        <span style="font-weight: 600; color: #333;">{alert.get('type', '')}</span>
                    </div>
                    <p style="margin: 4px 0; color: #555;">{alert.get('message', '')}</p>
                    <p style="margin: 4px 0; color: #666; font-size: 13px;"><b>建议行动:</b> {alert.get('action', '')}</p>
                </div>
                """, unsafe_allow_html=True)

        # 关键主题
        themes = results.get('themes', [])
        if themes:
            st.markdown("#### 📌 关键主题")
            theme_data = []
            for theme in themes[:10]:
                sentiment_color = {'positive': '🟢', 'negative': '🔴', 'neutral': '🟡'}
                theme_data.append({
                    '主题': theme.get('theme', ''),
                    '提及次数': theme.get('mention_count', 0),
                    '平均评分': theme.get('avg_rating', 0),
                    '情感': f"{sentiment_color.get(theme.get('sentiment', 'neutral'), '⚪')} {theme.get('sentiment', '')}",
                    '相关评论': theme.get('review_count', 0)
                })
            st.dataframe(theme_data, use_container_width=True, hide_index=True)

        # 投诉分析
        complaints = results.get('complaints', [])
        if complaints:
            st.markdown("#### ⚠️ 投诉分析")
            for complaint in complaints:
                with st.expander(f"{complaint.get('category', '')} ({complaint.get('count', 0)} 条)"):
                    st.markdown(f"**严重程度**: {complaint.get('severity', '中')}")
                    st.markdown(f"**平均评分**: {complaint.get('avg_rating', 0):.1f}")
                    if complaint.get('examples'):
                        st.markdown("**典型评论**:")
                        for ex in complaint['examples']:
                            st.markdown(f"> {ex}")

        # 好评亮点
        praises = results.get('praises', [])
        if praises:
            st.markdown("#### ✅ 好评亮点")
            for praise in praises:
                with st.expander(f"{praise.get('category', '')} ({praise.get('count', 0)} 条)"):
                    st.markdown(f"**平均评分**: {praise.get('avg_rating', 0):.1f}")
                    if praise.get('examples'):
                        st.markdown("**典型评论**:")
                        for ex in praise['examples']:
                            st.markdown(f"> {ex}")

        # 改进建议
        suggestions = results.get('suggestions', [])
        if suggestions:
            st.markdown("### 🎯 产品改进建议")
            for suggestion in suggestions:
                priority_color = {'紧急': '#dc3545', '高': '#fd7e14', '中': '#ffc107', '低': '#28a745'}
                color = priority_color.get(suggestion.get('priority', '中'), '#6c757d')

                with st.container():
                    st.markdown(f"""
                    <div style="border-left: 3px solid {color}; padding: 12px 16px; margin: 8px 0; background: #ffffff; border-radius: 0 8px 8px 0;">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                            <span style="background: {color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">{suggestion.get('priority', '中')}</span>
                            <span style="font-weight: 600; color: #333;">{suggestion.get('category', '')}</span>
                        </div>
                        <p style="margin: 4px 0; color: #555;"><b>问题:</b> {suggestion.get('issue', '')}</p>
                        <p style="margin: 4px 0; color: #666; font-size: 13px;"><b>建议:</b> {suggestion.get('suggestion', '')}</p>
                        <p style="margin: 4px 0; color: #666; font-size: 13px;"><b>预期效果:</b> {suggestion.get('expected_impact', '')}</p>
                    </div>
                    """, unsafe_allow_html=True)

    # ==================== 历史日志 ====================
    st.markdown("---")
    st.markdown("### 📝 执行日志")

    logs = db.get_task_logs(agent_id='review_agent', limit=20)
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
