"""
报告中心页面
汇总所有 Agent 生成的报告
"""

import streamlit as st
import pandas as pd
from datetime import datetime, timedelta

from ..services.database import get_database


def render_report_center_page():
    """渲染报告中心页面"""

    db = get_database()

    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #2c3e50;">📑 报告中心</h2>
        <p style="color: #6c757d;">汇总所有 Agent 生成的报告，统一管理和导出</p>
    </div>
    """, unsafe_allow_html=True)

    # ==================== 筛选栏 ====================
    st.markdown("---")
    col1, col2, col3, col4 = st.columns([2, 2, 2, 2])

    with col1:
        report_type_filter = st.selectbox(
            "报告类型",
            ["全部", "广告分析", "利润风控", "选品决策", "竞品分析", "Listing优化", "评论洞察", "运营简报"],
            index=0
        )

    with col2:
        agent_filter = st.selectbox(
            "生成 Agent",
            ["全部", "广告分析师", "利润风控员", "选品决策官", "竞品情报员", "Listing策略师", "评论洞察员", "运营总参谋"],
            index=0
        )

    with col3:
        date_range = st.selectbox(
            "时间范围",
            ["全部", "今天", "最近7天", "最近30天", "最近90天"],
            index=0
        )

    with col4:
        sort_by = st.selectbox(
            "排序方式",
            ["最新生成", "最早生成"],
            index=0
        )

    # ==================== 获取数据 ====================
    all_reports = db.get_all_reports(limit=300)

    # 报告类型映射
    type_mapping = {
        '广告分析': ['ads', 'advertising', '广告'],
        '利润风控': ['profit', '利润'],
        '选品决策': ['product_selection', '选品', 'product'],
        '竞品分析': ['competitor', '竞品'],
        'Listing优化': ['listing', 'listing'],
        '评论洞察': ['review', '评论'],
        '运营简报': ['briefing', 'director', '简报']
    }

    agent_mapping = {
        '广告分析师': 'ads_agent',
        '利润风控员': 'profit_agent',
        '选品决策官': 'product_selection',
        '竞品情报员': 'competitor_agent',
        'Listing策略师': 'listing_agent',
        '评论洞察员': 'review_agent',
        '运营总参谋': 'director_agent'
    }

    # 应用筛选
    filtered = all_reports

    if report_type_filter != "全部":
        keywords = type_mapping.get(report_type_filter, [])
        filtered = [r for r in filtered if any(
            kw in str(r.get('report_type', '')).lower() or kw in str(r.get('report_name', '')).lower()
            for kw in keywords
        )]

    if agent_filter != "全部":
        agent_id = agent_mapping.get(agent_filter, '')
        filtered = [r for r in filtered if str(r.get('generated_by', '')).lower() == agent_id.lower() or
                    agent_id in str(r.get('generated_by', '')).lower()]

    if date_range != "全部":
        now = datetime.now()
        if date_range == "今天":
            cutoff = now.strftime('%Y-%m-%d')
            filtered = [r for r in filtered if str(r.get('created_at', ''))[:10] >= cutoff]
        elif date_range == "最近7天":
            cutoff = (now - timedelta(days=7)).strftime('%Y-%m-%d')
            filtered = [r for r in filtered if str(r.get('created_at', ''))[:10] >= cutoff]
        elif date_range == "最近30天":
            cutoff = (now - timedelta(days=30)).strftime('%Y-%m-%d')
            filtered = [r for r in filtered if str(r.get('created_at', ''))[:10] >= cutoff]
        elif date_range == "最近90天":
            cutoff = (now - timedelta(days=90)).strftime('%Y-%m-%d')
            filtered = [r for r in filtered if str(r.get('created_at', ''))[:10] >= cutoff]

    # 排序
    filtered.sort(key=lambda x: x.get('created_at', ''), reverse=(sort_by == "最新生成"))

    # ==================== 统计卡片 ====================
    st.markdown("---")

    # 按类型统计
    type_counts = {}
    for r in all_reports:
        rtype = r.get('report_type', '其他')
        type_counts[rtype] = type_counts.get(rtype, 0) + 1

    total_count = len(all_reports)
    today_count = len([r for r in all_reports if str(r.get('created_at', ''))[:10] == datetime.now().strftime('%Y-%m-%d')])
    week_count = len([r for r in all_reports if str(r.get('created_at', ''))[:10] >= (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')])

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("总报告数", total_count)
    with col2:
        st.metric("今日生成", today_count)
    with col3:
        st.metric("本周生成", week_count)
    with col4:
        st.metric("筛选结果", len(filtered))

    # 类型分布
    if type_counts:
        st.markdown("#### 📊 报告类型分布")
        dist_cols = st.columns(min(len(type_counts), 6))
        for (rtype, count), col in zip(sorted(type_counts.items(), key=lambda x: x[1], reverse=True), dist_cols):
            with col:
                st.markdown(f"""
                <div style="text-align: center; padding: 12px; background: #ffffff; border-radius: 8px;">
                    <div style="font-size: 20px; font-weight: 700; color: #2563eb;">{count}</div>
                    <div style="font-size: 12px; color: #666;">{rtype}</div>
                </div>
                """, unsafe_allow_html=True)

    # ==================== 报告列表 ====================
    st.markdown("---")
    st.markdown(f"### 📋 报告列表 (共 {len(filtered)} 条)")

    if not filtered:
        st.info("暂无符合条件的报告\n\n提示：使用各 Agent 的分析功能可以自动生成报告")
    else:
        # 表格视图
        df_data = []
        for report in filtered:
            source = report.get('source', 'general')
            rtype = report.get('report_type', report.get('report_name', '未分类'))
            created = report.get('created_at', '')

            df_data.append({
                'ID': report.get('id', ''),
                '报告类型': rtype,
                '报告名称': report.get('report_name', report.get('content', '')[:50] if report.get('content') else ''),
                '产品/对象': report.get('product_name', report.get('report_date', 'N/A')),
                '来源': '系统生成' if source == 'general' else '产品评估',
                '生成者': report.get('generated_by', '系统自动'),
                '生成时间': created[:16] if created else ''
            })

        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # 详情卡片
        st.markdown("#### 📄 报告详情")
        for report in filtered[:20]:
            source = report.get('source', 'general')
            rtype = report.get('report_type', '未分类')
            created = report.get('created_at', '')

            with st.container():
                st.markdown(f"""
                <div style="border: 0.5px solid rgba(0,0,0,0.08); border-radius: 10px; padding: 16px; margin: 8px 0; background: #ffffff;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <div>
                            <span style="font-weight: 600; font-size: 16px; color: #1d1d1f;">{report.get('report_name', rtype)}</span>
                            <span style="background: rgba(0, 0, 0, 0.06); color: #86868b; padding: 2px 8px; border-radius: 4px; font-size: 11px; margin-left: 8px;">{rtype}</span>
                        </div>
                        <span style="color: #8e8e93; font-size: 12px;">{created[:16] if created else 'N/A'}</span>
                    </div>
                    <div style="display: flex; gap: 24px; color: #86868b; font-size: 13px; flex-wrap: wrap;">
                        <span>来源: {'系统报告' if source == 'general' else '产品评估'}</span>
                        <span>生成者: {report.get('generated_by', '系统自动')}</span>
                        {f'<span>日期: {report.get("report_date", "N/A")}</span>' if report.get('report_date') else ''}
                        {f'<span>总分: {report.get("total_score", "N/A")}</span>' if report.get('total_score') else ''}
                        {f'<span>决策: {report.get("decision", "N/A")}</span>' if report.get('decision') else ''}
                    </div>
                    {f'<div style="margin-top: 8px; font-size: 12px; color: #8e8e93;">文件路径: {report.get("file_path", "")}</div>' if report.get('file_path') else ''}
                    {f'<div style="margin-top: 8px; padding: 8px; background: #ffffff; border-radius: 4px; font-size: 13px; color: #86868b;">{report.get("content", "")[:200]}...</div>' if report.get('content') else ''}
                </div>
                """, unsafe_allow_html=True)

    # ==================== 数据导出 ====================
    if filtered:
        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("📥 导出筛选结果 (CSV)"):
                export_df = pd.DataFrame(filtered)
                csv = export_df.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label="⬇️ 下载 CSV",
                    data=csv,
                    file_name=f"reports_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
        with col2:
            if st.button("📥 导出全部报告 (CSV)"):
                export_df = pd.DataFrame(all_reports)
                csv = export_df.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    label="⬇️ 下载全部",
                    data=csv,
                    file_name=f"all_reports_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
