"""
Listing 策略师 Agent 页面
分析Listing质量，提供优化建议
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..agents.listing_agent import ListingAgent
from ..services.database import get_database
from ..components.agent_card import render_agent_card


def render_listing_agent_page():
    """渲染Listing策略师页面"""

    # 初始化 session state
    if 'listing_data' not in st.session_state:
        st.session_state.listing_data = None
    if 'listing_results' not in st.session_state:
        st.session_state.listing_results = None

    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #9b59b6;">📝 Listing 策略师 Agent</h2>
        <p style="color: #6c757d;">上传Listing数据，AI 分析质量并提供优化建议</p>
    </div>
    """, unsafe_allow_html=True)

    # 初始化 Agent
    agent = ListingAgent()
    db = get_database()

    # ==================== Agent 状态 ====================
    agent_status = agent.get_status()
    col1, col2 = st.columns([3, 1])

    with col1:
        render_agent_card(agent_status, expanded=True)
    with col2:
        if st.button("🔄 刷新状态", key="list_refresh"):
            st.rerun()

        if st.button("🔴 重置 Agent", key="list_reset"):
            agent.reset()
            st.session_state.listing_data = None
            st.session_state.listing_results = None
            st.rerun()

    st.markdown("---")

    # ==================== 文件上传 ====================
    st.markdown("### 📤 上传 Listing 数据")

    uploaded_file = st.file_uploader(
        "上传 Listing 数据 (CSV/XLSX)",
        type=['csv', 'xlsx', 'xls'],
        help="数据应包含以下字段：\n- asin\n- product_name\n- title (标题)\n- bullet_points (要点，换行分隔)\n- description (描述)\n- backend_keywords (后台关键词，逗号分隔)\n- images_count (图片数量)\n- rating (评分)\n- review_count (评论数)"
    )

    asin_input = st.text_input("指定 ASIN（可选）", placeholder="例如: B08N5WRWNW")

    # ==================== 执行分析 ====================
    if uploaded_file and st.button("🔍 开始分析", type="primary", use_container_width=True):
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)

            st.success(f"✅ 已加载 Listing 数据: {len(df)} 个产品")

            with st.expander("📋 数据预览"):
                st.dataframe(df.head(10), use_container_width=True)

            st.session_state.listing_data = df

            with st.spinner("📝 Listing 策略师工作中..."):
                results = agent.run(data=df, asin=asin_input if asin_input else None)

            if results.get('success'):
                st.session_state.listing_results = results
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
    if st.session_state.listing_results:
        st.markdown("---")
        st.markdown("### 📊 Listing 质量分析")

        results = st.session_state.listing_results
        summary = results.get('summary', {})
        analysis = results.get('analysis', {})

        # 综合评分
        total_score = summary.get('total_score', 0)
        score_level = summary.get('score_level', '未知')
        score_color = '#28a745' if total_score >= 80 else '#fd7e14' if total_score >= 60 else '#dc3545'

        st.markdown(f"""
        <div style="text-align: center; padding: 20px; background: #ffffff; border-radius: 12px; margin-bottom: 20px;">
            <div style="font-size: 14px; color: #6c757d; margin-bottom: 8px;">Listing 综合评分</div>
            <div style="font-size: 48px; font-weight: 700; color: {score_color};">{total_score:.0f}</div>
            <div style="font-size: 16px; color: {score_color}; font-weight: 600;">{score_level}</div>
        </div>
        """, unsafe_allow_html=True)

        # 分项评分
        st.markdown("#### 分项评分")
        col1, col2, col3, col4, col5 = st.columns(5)

        categories = [
            ('标题', 'title', '#3498db'),
            ('要点', 'bullets', '#2ecc71'),
            ('描述', 'description', '#9b59b6'),
            ('关键词', 'keywords', '#e67e22'),
            ('图片', 'images', '#e74c3c')
        ]

        for (label, key, color), col in zip(categories, [col1, col2, col3, col4, col5]):
            score = analysis.get(key, {}).get('score', 0)
            with col:
                st.markdown(f"""
                <div style="text-align: center; padding: 12px; border: 2px solid {color}; border-radius: 8px;">
                    <div style="font-size: 24px; font-weight: 700; color: {color};">{score:.0f}</div>
                    <div style="font-size: 12px; color: #666;">{label}</div>
                </div>
                """, unsafe_allow_html=True)

        # 详细分析
        st.markdown("#### 详细分析")

        # 标题分析
        title_analysis = analysis.get('title', {})
        with st.expander("📌 标题分析"):
            st.markdown(f"**字数**: {title_analysis.get('length', 0)} 字符")
            st.markdown(f"**词数**: {title_analysis.get('word_count', 0)} 个")
            st.markdown(f"**评分**: {title_analysis.get('score', 0)}/100")
            if title_analysis.get('issues'):
                st.markdown("**问题**:")
                for issue in title_analysis['issues']:
                    st.markdown(f"- ⚠️ {issue}")

        # 要点分析
        bullets_analysis = analysis.get('bullets', {})
        with st.expander("📌 Bullet Points 分析"):
            st.markdown(f"**要点数量**: {bullets_analysis.get('count', 0)} / 5")
            st.markdown(f"**平均长度**: {bullets_analysis.get('avg_length', 0):.0f} 字符")
            st.markdown(f"**评分**: {bullets_analysis.get('score', 0)}/100")
            if bullets_analysis.get('issues'):
                st.markdown("**问题**:")
                for issue in bullets_analysis['issues']:
                    st.markdown(f"- ⚠️ {issue}")
            if bullets_analysis.get('examples'):
                st.markdown("**示例**:")
                for ex in bullets_analysis['examples'][:2]:
                    st.markdown(f"> {ex[:100]}...")

        # 描述分析
        desc_analysis = analysis.get('description', {})
        with st.expander("📌 描述分析"):
            st.markdown(f"**长度**: {desc_analysis.get('length', 0)} 字符")
            st.markdown(f"**A+内容**: {'✅ 有' if desc_analysis.get('has_html') else '❌ 无'}")
            st.markdown(f"**评分**: {desc_analysis.get('score', 0)}/100")
            if desc_analysis.get('issues'):
                st.markdown("**问题**:")
                for issue in desc_analysis['issues']:
                    st.markdown(f"- ⚠️ {issue}")

        # 关键词分析
        keywords_analysis = analysis.get('keywords', {})
        with st.expander("📌 关键词分析"):
            st.markdown(f"**后台关键词数**: {keywords_analysis.get('backend_count', 0)}")
            st.markdown(f"**覆盖率**: {keywords_analysis.get('coverage', 0):.1f}%")
            st.markdown(f"**评分**: {keywords_analysis.get('score', 0)}/100")
            if keywords_analysis.get('suggested_keywords'):
                st.markdown("**建议补充关键词**: " + ", ".join(keywords_analysis['suggested_keywords'][:5]))

        # 图片分析
        images_analysis = analysis.get('images', {})
        with st.expander("📌 图片分析"):
            st.markdown(f"**图片数量**: {images_analysis.get('count', 0)} / 7+")
            st.markdown(f"**评分**: {images_analysis.get('score', 0)}/100")
            if images_analysis.get('recommendations'):
                st.markdown("**建议图片类型**:")
                for rec in images_analysis['recommendations']:
                    st.markdown(f"- 📷 {rec}")

        # 优化建议
        suggestions = results.get('suggestions', [])
        if suggestions:
            st.markdown("### 🎯 优化建议")
            for suggestion in suggestions:
                priority_colors = {'紧急': '#dc3545', '高': '#fd7e14', '中': '#ffc107', '低': '#28a745'}
                p_color = priority_colors.get(suggestion.get('priority', '中'), '#6c757d')

                with st.container():
                    st.markdown(f"""
                    <div style="border-left: 3px solid {p_color}; padding: 12px 16px; margin: 8px 0; background: #ffffff; border-radius: 0 8px 8px 0;">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                            <span style="background: {p_color}; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">{suggestion.get('priority', '中')}</span>
                            <span style="font-weight: 600; color: #333;">{suggestion.get('category', '')}</span>
                        </div>
                        <p style="margin: 4px 0; color: #555; font-size: 14px;"><b>问题:</b> {suggestion.get('issue', '')}</p>
                        <div style="display: flex; gap: 16px; margin-top: 8px; font-size: 13px;">
                            <span><b>行动:</b> {suggestion.get('action', '')}</span>
                            <span><b>预期效果:</b> {suggestion.get('expected_impact', '')}</span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    # ==================== 历史日志 ====================
    st.markdown("---")
    st.markdown("### 📝 执行日志")

    logs = db.get_task_logs(agent_id='listing_agent', limit=20)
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
