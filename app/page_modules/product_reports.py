"""
产品评估报告页面
查看历史选品决策报告
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..services.database import get_database


def render_product_reports_page():
    """渲染产品评估报告页面"""

    db = get_database()

    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #2c3e50;">📋 产品评估报告</h2>
        <p style="color: #6c757d;">查看历史选品决策报告，追踪评估结果</p>
    </div>
    """, unsafe_allow_html=True)

    # ==================== 筛选栏 ====================
    st.markdown("---")
    col1, col2, col3 = st.columns([2, 2, 2])

    with col1:
        decision_filter = st.selectbox(
            "决策结果",
            ["全部", "强烈推荐", "推荐", "观望", "不推荐"],
            index=0
        )

    with col2:
        min_score = st.number_input("最低总分", min_value=0.0, max_value=100.0, value=0.0)

    with col3:
        sort_by = st.selectbox(
            "排序方式",
            ["最新生成", "总分(高→低)", "总分(低→高)"],
            index=0
        )

    # ==================== 获取数据 ====================
    reports = db.get_product_reports(limit=200)

    # 应用筛选
    filtered = reports
    if decision_filter != "全部":
        filtered = [r for r in filtered if r.get('decision') == decision_filter]
    if min_score > 0:
        filtered = [r for r in filtered if (r.get('total_score') or 0) >= min_score]

    # 排序
    if sort_by == "最新生成":
        filtered.sort(key=lambda x: x.get('created_at', ''), reverse=True)
    elif sort_by == "总分(高→低)":
        filtered.sort(key=lambda x: x.get('total_score', 0) or 0, reverse=True)
    elif sort_by == "总分(低→高)":
        filtered.sort(key=lambda x: x.get('total_score', 0) or 0)

    # ==================== 统计卡片 ====================
    st.markdown("---")
    total_count = len(reports)
    strong_count = len([r for r in reports if r.get('decision') == '强烈推荐'])
    recommend_count = len([r for r in reports if r.get('decision') == '推荐'])
    avg_score = sum(r.get('total_score', 0) or 0 for r in reports) / len(reports) if reports else 0

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("总报告数", total_count)
    with col2:
        st.metric("强烈推荐", strong_count)
    with col3:
        st.metric("推荐", recommend_count)
    with col4:
        st.metric("平均总分", f"{avg_score:.1f}")

    # ==================== 添加新报告 ====================
    with st.expander("➕ 手动添加报告"):
        with st.form("add_report"):
            col1, col2 = st.columns(2)
            with col1:
                report_name = st.text_input("报告名称 *")
                product_name = st.text_input("产品名称 *")
                total_score = st.number_input("总分", min_value=0.0, max_value=100.0, value=50.0)
            with col2:
                decision = st.selectbox("决策结果", ["强烈推荐", "推荐", "观望", "不推荐"])
                generated_by = st.text_input("生成者", value="手动录入")
                file_path = st.text_input("文件路径（可选）")

            submitted = st.form_submit_button("💾 保存报告", use_container_width=True)

            if submitted and report_name and product_name:
                record = {
                    'report_name': report_name,
                    'product_name': product_name,
                    'total_score': total_score,
                    'decision': decision,
                    'file_path': file_path,
                    'generated_by': generated_by
                }
                db.save_product_report(record)
                st.success("✅ 报告已保存！")
                st.rerun()

    # ==================== 报告列表 ====================
    st.markdown("---")
    st.markdown(f"### 📋 报告列表 (共 {len(filtered)} 条)")

    if not filtered:
        st.info("暂无产品评估报告\n\n提示：使用选品决策官 Agent 可以自动生成评估报告")
    else:
        # 表格视图
        df_data = []
        for report in filtered:
            score = report.get('total_score', 0) or 0
            decision = report.get('decision', '')
            decision_icon = {'强烈推荐': '⭐⭐', '推荐': '⭐', '观望': '👀', '不推荐': '❌'}

            df_data.append({
                'ID': report.get('id', ''),
                '报告名称': report.get('report_name', ''),
                '产品名称': report.get('product_name', ''),
                '总分': f"{score:.1f}",
                '决策': f"{decision_icon.get(decision, '')} {decision}",
                '生成者': report.get('generated_by', ''),
                '生成时间': report.get('created_at', '')[:16] if report.get('created_at') else ''
            })

        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # 详情卡片
        st.markdown("#### 📄 报告详情")
        for report in filtered[:15]:
            score = report.get('total_score', 0) or 0
            decision = report.get('decision', '')
            decision_color = {'强烈推荐': '#28a745', '推荐': '#6f42c1', '观望': '#fd7e14', '不推荐': '#dc3545'}
            color = decision_color.get(decision, '#6c757d')

            with st.container():
                st.markdown(f"""
                <div style="border: 0.5px solid rgba(0,0,0,0.08); border-radius: 10px; padding: 16px; margin: 8px 0; background: #ffffff;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                        <span style="font-weight: 600; font-size: 16px; color: #1d1d1f;">{report.get('report_name', '未命名')}</span>
                        <span style="background: {color}; color: white; padding: 3px 10px; border-radius: 20px; font-size: 12px;">{decision}</span>
                    </div>
                    <div style="display: flex; gap: 24px; color: #86868b; font-size: 13px;">
                        <span>产品: {report.get('product_name', 'N/A')}</span>
                        <span>总分: <b style="color: {color};">{score:.1f}</b></span>
                        <span>生成者: {report.get('generated_by', 'N/A')}</span>
                        <span>时间: {report.get('created_at', '')[:16] if report.get('created_at') else 'N/A'}</span>
                    </div>
                    {f'<div style="margin-top: 8px; font-size: 12px; color: #8e8e93;">文件: {report.get("file_path", "")}</div>' if report.get('file_path') else ''}
                </div>
                """, unsafe_allow_html=True)

    # ==================== 数据导出 ====================
    if filtered:
        st.markdown("---")
        if st.button("📥 导出报告列表 (CSV)"):
            export_df = pd.DataFrame(filtered)
            csv = export_df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                label="⬇️ 下载 CSV",
                data=csv,
                file_name=f"product_reports_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
