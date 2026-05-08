"""
市场机会库页面
管理产品机会和评估状态
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from ..services.database import get_database


def render_market_opportunities_page():
    """渲染市场机会库页面"""

    db = get_database()

    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #2c3e50;">📈 市场机会库</h2>
        <p style="color: #6c757d;">管理产品机会，跟踪评估状态，筛选优质项目</p>
    </div>
    """, unsafe_allow_html=True)

    # ==================== 筛选栏 ====================
    st.markdown("---")
    col1, col2, col3, col4 = st.columns([2, 2, 2, 2])

    with col1:
        status_filter = st.selectbox(
            "评估状态",
            ["全部", "评估中", "通过", "拒绝", "观望"],
            index=0
        )

    with col2:
        competition_filter = st.selectbox(
            "竞争强度",
            ["全部", "低", "中", "高"],
            index=0
        )

    with col3:
        risk_filter = st.selectbox(
            "风险等级",
            ["全部", "低", "中", "高"],
            index=0
        )

    with col4:
        sort_by = st.selectbox(
            "排序方式",
            ["总分(高→低)", "总分(低→高)", "最新评估", "利润率"],
            index=0
        )

    # ==================== 获取数据 ====================
    opportunities = db.get_market_opportunities(limit=200)

    # 应用筛选
    filtered = opportunities
    if status_filter != "全部":
        filtered = [o for o in filtered if o.get('status') == status_filter]
    if competition_filter != "全部":
        filtered = [o for o in filtered if o.get('competition_level') == competition_filter]
    if risk_filter != "全部":
        filtered = [o for o in filtered if o.get('risk_level') == risk_filter]

    # 排序
    if sort_by == "总分(高→低)":
        filtered.sort(key=lambda x: x.get('total_score', 0) or 0, reverse=True)
    elif sort_by == "总分(低→高)":
        filtered.sort(key=lambda x: x.get('total_score', 0) or 0)
    elif sort_by == "最新评估":
        filtered.sort(key=lambda x: x.get('evaluated_at', ''), reverse=True)
    elif sort_by == "利润率":
        filtered.sort(key=lambda x: x.get('margin_rate', 0) or 0, reverse=True)

    # ==================== 统计卡片 ====================
    st.markdown("---")
    total_count = len(opportunities)
    passed_count = len([o for o in opportunities if o.get('status') == '通过'])
    rejected_count = len([o for o in opportunities if o.get('status') == '拒绝'])
    evaluating_count = len([o for o in opportunities if o.get('status') == '评估中'])

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("总机会数", total_count)
    with col2:
        st.metric("评估中", evaluating_count)
    with col3:
        st.metric("已通过", passed_count)
    with col4:
        st.metric("已拒绝", rejected_count)

    # ==================== 添加新机会 ====================
    with st.expander("➕ 添加新机会"):
        with st.form("add_opportunity"):
            col1, col2 = st.columns(2)
            with col1:
                product_name = st.text_input("产品名称 *")
                category = st.text_input("类目")
                margin_rate = st.number_input("预估利润率 (%)", min_value=0.0, max_value=100.0, value=20.0)
                estimated_sales = st.number_input("预估月销", min_value=0, value=100)
            with col2:
                profit_score = st.slider("利润评分", 0, 100, 50)
                competition_score = st.slider("竞争评分", 0, 100, 50)
                demand_score = st.slider("需求评分", 0, 100, 50)
                risk_score = st.slider("风险评分", 0, 100, 50)

            notes = st.text_area("备注")
            submitted = st.form_submit_button("💾 保存机会", use_container_width=True)

            if submitted and product_name:
                total_score = (profit_score + competition_score + demand_score + (100 - risk_score)) / 4
                decision = "通过" if total_score >= 70 else "拒绝" if total_score < 50 else "观望"
                competition_level = "低" if competition_score >= 70 else "高" if competition_score < 40 else "中"
                risk_level = "低" if risk_score <= 30 else "高" if risk_score > 70 else "中"

                record = {
                    'product_name': product_name,
                    'category': category,
                    'total_score': round(total_score, 1),
                    'profit_score': profit_score,
                    'competition_score': competition_score,
                    'demand_score': demand_score,
                    'risk_score': risk_score,
                    'decision': decision,
                    'margin_rate': margin_rate,
                    'estimated_monthly_sales': estimated_sales,
                    'competition_level': competition_level,
                    'risk_level': risk_level,
                    'status': '评估中',
                    'notes': notes
                }
                db.save_market_opportunity(record)
                st.success("✅ 机会已保存！")
                st.rerun()

    # ==================== 机会列表 ====================
    st.markdown("---")
    st.markdown(f"### 📋 机会列表 (共 {len(filtered)} 条)")

    if not filtered:
        st.info("暂无符合条件的市场机会")
    else:
        # 表格视图
        df_data = []
        for opp in filtered:
            score = opp.get('total_score', 0) or 0
            score_color = '🟢' if score >= 70 else '🟡' if score >= 50 else '🔴'
            decision_color = {'通过': 'green', '拒绝': 'red', '观望': 'orange', '评估中': 'blue'}
            status_color = {'通过': 'green', '拒绝': 'red', '观望': 'orange', '评估中': 'blue'}

            df_data.append({
                'ID': opp.get('id', ''),
                '产品名称': opp.get('product_name', ''),
                '类目': opp.get('category', ''),
                f'总分 {score_color}': f"{score:.1f}",
                '利润': f"{opp.get('margin_rate', 0):.1f}%",
                '竞争': opp.get('competition_level', ''),
                '风险': opp.get('risk_level', ''),
                '决策': opp.get('decision', ''),
                '状态': opp.get('status', ''),
                '评估时间': opp.get('evaluated_at', '')[:10] if opp.get('evaluated_at') else ''
            })

        df = pd.DataFrame(df_data)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # 详情展开
        st.markdown("#### 🔍 机会详情")
        for opp in filtered[:20]:  # 限制显示数量
            score = opp.get('total_score', 0) or 0
            score_class = 'success' if score >= 70 else 'warning' if score >= 50 else 'danger'

            with st.expander(f"{opp.get('product_name', '未命名')} | 总分: {score:.1f} | 状态: {opp.get('status', '')}"):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown(f"**类目**: {opp.get('category', 'N/A')}")
                    st.markdown(f"**利润率**: {opp.get('margin_rate', 0):.1f}%")
                    st.markdown(f"**预估月销**: {opp.get('estimated_monthly_sales', 0)}")
                with col2:
                    st.markdown(f"**竞争强度**: {opp.get('competition_level', 'N/A')}")
                    st.markdown(f"**风险等级**: {opp.get('risk_level', 'N/A')}")
                    st.markdown(f"**决策**: {opp.get('decision', 'N/A')}")
                with col3:
                    st.markdown(f"**利润评分**: {opp.get('profit_score', 0)}")
                    st.markdown(f"**竞争评分**: {opp.get('competition_score', 0)}")
                    st.markdown(f"**需求评分**: {opp.get('demand_score', 0)}")

                st.markdown(f"**备注**: {opp.get('notes', '无')}")

                # 状态更新
                new_status = st.selectbox(
                    "更新状态",
                    ["评估中", "通过", "拒绝", "观望"],
                    index=["评估中", "通过", "拒绝", "观望"].index(opp.get('status', '评估中')),
                    key=f"status_{opp.get('id')}"
                )
                if st.button("💾 更新", key=f"update_{opp.get('id')}"):
                    db.update_opportunity_status(opp.get('id'), new_status)
                    st.success("✅ 状态已更新！")
                    st.rerun()

    # ==================== 数据导出 ====================
    if filtered:
        st.markdown("---")
        if st.button("📥 导出机会列表 (CSV)"):
            export_df = pd.DataFrame(filtered)
            csv = export_df.to_csv(index=False).encode('utf-8-sig')
            st.download_button(
                label="⬇️ 下载 CSV",
                data=csv,
                file_name=f"market_opportunities_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
