"""
选品决策官页面
产品评估、评分和报告
"""

import streamlit as st
import pandas as pd
from datetime import datetime

from app.agents.product_selection_agent import ProductSelectionAgent
from app.services.database import get_database


def render_product_selection_page():
    """渲染选品决策官页面"""
    
    # 页面标题
    st.markdown("""
    <div style="margin-bottom: 24px;">
        <h1>选品决策官 Agent</h1>
        <p style="color: #86868b; font-size: 14px; margin-top: 4px;">
            从需求、竞争、利润、差异化和风险多个维度判断新品是否值得进入
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # 初始化 session state
    if 'product_selection_data' not in st.session_state:
        st.session_state.product_selection_data = {}
    if 'evaluation_result' not in st.session_state:
        st.session_state.evaluation_result = None
    
    # 创建标签页
    tabs = st.tabs([
        "📋 产品信息",
        "📊 市场数据",
        "🏷️ 竞品分析",
        "💰 利润测算",
        "🎯 六维评分",
        "📑 决策报告"
    ])
    
    # Tab 1: 产品基础信息
    with tabs[0]:
        render_product_info_form()
    
    # Tab 2: 市场数据
    with tabs[1]:
        render_market_data_form()
    
    # Tab 3: 竞品分析
    with tabs[2]:
        render_competitor_analysis()
    
    # Tab 4: 利润测算
    with tabs[3]:
        render_profit_calculation()
    
    # Tab 5: 六维评分
    with tabs[4]:
        render_scoring()
    
    # Tab 6: 决策报告
    with tabs[5]:
        render_decision_report()


def render_product_info_form():
    """渲染产品基础信息表单"""
    st.markdown("<h3>产品基础信息</h3>", unsafe_allow_html=True)
    
    with st.form("product_info_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            product_name = st.text_input(
                "产品名称 *",
                value=st.session_state.product_selection_data.get('product_name', ''),
                placeholder="例如：Silicone Ice Ball Mold"
            )
            target_market = st.selectbox(
                "目标站点",
                ["Amazon US", "Amazon UK", "Amazon DE", "Amazon JP", "Amazon CA"],
                index=0
            )
            category = st.text_input(
                "目标类目",
                value=st.session_state.product_selection_data.get('category', ''),
                placeholder="例如：Kitchen & Dining"
            )
            core_keywords = st.text_input(
                "核心关键词",
                value=st.session_state.product_selection_data.get('core_keywords', ''),
                placeholder="例如：ice ball maker mold"
            )
        
        with col2:
            target_price = st.number_input(
                "预计售价 (USD) *",
                min_value=0.0,
                value=float(st.session_state.product_selection_data.get('target_price', 19.99)),
                step=0.01
            )
            product_cost = st.number_input(
                "产品成本 (USD) *",
                min_value=0.0,
                value=float(st.session_state.product_selection_data.get('product_cost', 5.50)),
                step=0.01
            )
            packaging_cost = st.number_input(
                "包装成本 (USD)",
                min_value=0.0,
                value=float(st.session_state.product_selection_data.get('packaging_cost', 0.50)),
                step=0.01
            )
            shipping_cost = st.number_input(
                "头程成本 (USD)",
                min_value=0.0,
                value=float(st.session_state.product_selection_data.get('shipping_cost', 1.20)),
                step=0.01
            )
        
        # 第二行
        col3, col4 = st.columns(2)
        with col3:
            fba_fee = st.number_input(
                "FBA Fee (USD)",
                min_value=0.0,
                value=float(st.session_state.product_selection_data.get('fba_fee', 3.50)),
                step=0.01
            )
            referral_fee_rate = st.number_input(
                "平台佣金比例 (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(st.session_state.product_selection_data.get('referral_fee_rate', 15.0)),
                step=0.5
            )
        
        with col4:
            target_users = st.text_input(
                "目标用户",
                value=st.session_state.product_selection_data.get('target_users', ''),
                placeholder="例如：家庭用户、酒吧、餐厅"
            )
            core_selling_points = st.text_area(
                "核心卖点",
                value=st.session_state.product_selection_data.get('core_selling_points', ''),
                placeholder="例如：易脱模、食品级硅胶、大容量",
                height=80
            )
        
        # 第三行
        col5, col6 = st.columns(2)
        with col5:
            supply_chain_advantage = st.text_area(
                "供应链优势",
                value=st.session_state.product_selection_data.get('supply_chain_advantage', ''),
                placeholder="例如：自有工厂、专利设计、快速打样",
                height=80
            )
        with col6:
            differentiation_direction = st.text_area(
                "差异化方向",
                value=st.session_state.product_selection_data.get('differentiation_direction', ''),
                placeholder="例如：结构改进、材质升级、套装组合",
                height=80
            )
        
        notes = st.text_area(
            "备注",
            value=st.session_state.product_selection_data.get('notes', ''),
            placeholder="其他补充信息...",
            height=60
        )
        
        submitted = st.form_submit_button("💾 保存产品信息", type="primary")
        
        if submitted:
            st.session_state.product_selection_data.update({
                'product_name': product_name,
                'target_market': target_market,
                'category': category,
                'core_keywords': core_keywords,
                'target_price': target_price,
                'product_cost': product_cost,
                'packaging_cost': packaging_cost,
                'shipping_cost': shipping_cost,
                'fba_fee': fba_fee,
                'referral_fee_rate': referral_fee_rate,
                'target_users': target_users,
                'core_selling_points': core_selling_points,
                'supply_chain_advantage': supply_chain_advantage,
                'differentiation_direction': differentiation_direction,
                'notes': notes
            })
            st.success("✅ 产品信息已保存")


def render_market_data_form():
    """渲染市场数据表单"""
    st.markdown("<h3>市场数据录入</h3>", unsafe_allow_html=True)
    
    with st.form("market_data_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            keyword_search_volume = st.number_input(
                "核心关键词月搜索量",
                min_value=0,
                value=int(st.session_state.product_selection_data.get('keyword_search_volume', 50000)),
                step=1000
            )
            aba_rank = st.number_input(
                "ABA 排名",
                min_value=0,
                value=int(st.session_state.product_selection_data.get('aba_rank', 15000)),
                step=1000
            )
            top10_avg_price = st.number_input(
                "Top 10 平均售价 (USD)",
                min_value=0.0,
                value=float(st.session_state.product_selection_data.get('top10_avg_price', 18.99)),
                step=0.01
            )
            top10_avg_reviews = st.number_input(
                "Top 10 平均 Review 数",
                min_value=0,
                value=int(st.session_state.product_selection_data.get('top10_avg_reviews', 2500)),
                step=100
            )
            top10_avg_rating = st.number_input(
                "Top 10 平均 Rating",
                min_value=1.0,
                max_value=5.0,
                value=float(st.session_state.product_selection_data.get('top10_avg_rating', 4.2)),
                step=0.1
            )
            top10_avg_monthly_sales = st.number_input(
                "Top 10 预估月销量",
                min_value=0,
                value=int(st.session_state.product_selection_data.get('top10_avg_monthly_sales', 1200)),
                step=100
            )
        
        with col2:
            main_price_range = st.text_input(
                "主流价格带",
                value=st.session_state.product_selection_data.get('main_price_range', '15-25'),
                placeholder="例如：15-25"
            )
            new_product_count = st.number_input(
                "新品数量（近3个月）",
                min_value=0,
                value=int(st.session_state.product_selection_data.get('new_product_count', 3)),
                step=1
            )
            
            has_seasonality = st.selectbox(
                "是否有明显季节性",
                ["否", "是", "不确定"],
                index=["否", "是", "不确定"].index(
                    st.session_state.product_selection_data.get('has_seasonality', '否')
                )
            )
            has_brand_monopoly = st.selectbox(
                "是否有品牌垄断",
                ["否", "是", "不确定"],
                index=["否", "是", "不确定"].index(
                    st.session_state.product_selection_data.get('has_brand_monopoly', '否')
                )
            )
            has_compliance_barrier = st.selectbox(
                "是否有合规门槛",
                ["否", "是", "不确定"],
                index=["否", "是", "不确定"].index(
                    st.session_state.product_selection_data.get('has_compliance_barrier', '否')
                )
            )
            
            has_clear_pain_points = st.checkbox(
                "是否有明确差评痛点",
                value=st.session_state.product_selection_data.get('has_clear_pain_points', True)
            )
            
            homogeneity_level = st.selectbox(
                "产品同质化程度",
                ["低", "中等", "高"],
                index=["低", "中等", "高"].index(
                    st.session_state.product_selection_data.get('homogeneity_level', '中等')
                )
            )
        
        # 差异化方向
        differentiation_directions = st.multiselect(
            "差异化方向（多选）",
            ["结构改进", "材质升级", "套装组合", "视觉设计", "包装优化", "场景细分", "功能增加"],
            default=st.session_state.product_selection_data.get('differentiation_directions', ["结构改进", "材质升级"])
        )
        
        return_risk = st.selectbox(
            "退货风险",
            ["低", "中等", "高"],
            index=["低", "中等", "高"].index(
                st.session_state.product_selection_data.get('return_risk', '中等')
            )
        )
        
        submitted = st.form_submit_button("💾 保存市场数据", type="primary")
        
        if submitted:
            st.session_state.product_selection_data.update({
                'keyword_search_volume': keyword_search_volume,
                'aba_rank': aba_rank,
                'top10_avg_price': top10_avg_price,
                'top10_avg_reviews': top10_avg_reviews,
                'top10_avg_rating': top10_avg_rating,
                'top10_avg_monthly_sales': top10_avg_monthly_sales,
                'main_price_range': main_price_range,
                'new_product_count': new_product_count,
                'has_seasonality': has_seasonality,
                'has_brand_monopoly': has_brand_monopoly,
                'has_compliance_barrier': has_compliance_barrier,
                'has_clear_pain_points': has_clear_pain_points,
                'homogeneity_level': homogeneity_level,
                'differentiation_directions': differentiation_directions,
                'return_risk': return_risk
            })
            st.success("✅ 市场数据已保存")


def render_competitor_analysis():
    """渲染竞品分析"""
    st.markdown("<h3>竞品数据上传</h3>", unsafe_allow_html=True)
    
    # 文件上传
    uploaded_file = st.file_uploader(
        "上传竞品数据 (CSV/Excel)",
        type=['csv', 'xlsx', 'xls'],
        help="支持 CSV 或 Excel 格式，包含 ASIN、Brand、Price、Rating、Reviews 等字段"
    )
    
    if uploaded_file is not None:
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.session_state.product_selection_data['competitor_data'] = df.to_dict('records')
            st.success(f"✅ 已加载 {len(df)} 条竞品数据")
            
            # 展示竞品表格
            st.dataframe(df, use_container_width=True)
            
        except Exception as e:
            st.error(f"❌ 文件解析失败: {str(e)}")
    else:
        st.info("📎 未上传竞品明细，系统将基于手动市场数据进行初步判断，准确性较低。")
        
        # 手动输入竞品
        st.markdown("<h4>或手动添加竞品</h4>", unsafe_allow_html=True)
        
        with st.form("competitor_form"):
            col1, col2, col3 = st.columns(3)
            with col1:
                asin = st.text_input("ASIN", placeholder="B08XXX1234")
                brand = st.text_input("Brand", placeholder="Brand Name")
                price = st.number_input("Price", min_value=0.0, step=0.01)
            with col2:
                rating = st.number_input("Rating", min_value=1.0, max_value=5.0, step=0.1)
                reviews = st.number_input("Reviews", min_value=0, step=1)
                monthly_sales = st.number_input("Monthly Sales", min_value=0, step=10)
            with col3:
                main_selling_point = st.text_input("Main Selling Point")
                negative_pain_point = st.text_input("Negative Pain Point")
                notes = st.text_input("Notes")
            
            submitted = st.form_submit_button("添加竞品")
            
            if submitted:
                if 'competitor_data' not in st.session_state.product_selection_data:
                    st.session_state.product_selection_data['competitor_data'] = []
                
                st.session_state.product_selection_data['competitor_data'].append({
                    'ASIN': asin,
                    'Brand': brand,
                    'Price': price,
                    'Rating': rating,
                    'Reviews': reviews,
                    'Monthly Sales': monthly_sales,
                    'Main Selling Point': main_selling_point,
                    'Negative Pain Point': negative_pain_point,
                    'Notes': notes
                })
                st.success("✅ 竞品已添加")
    
    # 显示已添加的竞品
    if 'competitor_data' in st.session_state.product_selection_data:
        competitors = st.session_state.product_selection_data['competitor_data']
        if competitors:
            st.markdown(f"<h4>已添加 {len(competitors)} 个竞品</h4>", unsafe_allow_html=True)
            df_comp = pd.DataFrame(competitors)
            st.dataframe(df_comp, use_container_width=True)


def render_profit_calculation():
    """渲染利润测算"""
    st.markdown("<h3>成本利润测算</h3>", unsafe_allow_html=True)
    
    data = st.session_state.product_selection_data
    
    if not data.get('target_price') or not data.get('product_cost'):
        st.warning("⚠️ 请先填写产品基础信息中的售价和成本")
        return
    
    # 计算利润
    from app.services.profit_calculator import ProfitCalculator
    calculator = ProfitCalculator()
    
    result = calculator.calculate(
        target_price=float(data.get('target_price', 0)),
        product_cost=float(data.get('product_cost', 0)),
        packaging_cost=float(data.get('packaging_cost', 0)),
        shipping_cost=float(data.get('shipping_cost', 0)),
        fba_fee=float(data.get('fba_fee', 0)),
        referral_fee_rate=float(data.get('referral_fee_rate', 15)),
        target_net_margin=10
    )
    
    # 显示结果
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("预计售价", f"${result['target_price']:.2f}")
        st.metric("产品成本", f"${result['product_cost']:.2f}")
        st.metric("包装成本", f"${result['packaging_cost']:.2f}")
        st.metric("头程成本", f"${result['shipping_cost']:.2f}")
    
    with col2:
        st.metric("FBA Fee", f"${result['fba_fee']:.2f}")
        st.metric("平台佣金", f"${result['referral_fee']:.2f} ({result['referral_fee_rate']}%)")
        st.metric("总成本", f"${result['total_cost']:.2f}")
        st.metric("单件毛利", f"${result['unit_profit']:.2f}")
    
    with col3:
        # 毛利率颜色
        margin_color = "normal"
        if result['profit_margin'] < 10:
            margin_color = "inverse"
        elif result['profit_margin'] > 30:
            margin_color = "normal"
        
        st.metric("毛利率", f"{result['profit_margin']:.1f}%", delta_color=margin_color)
        st.metric("盈亏平衡 ACoS", f"{result['break_even_acos']:.1f}%")
        st.metric("安全 ACoS", f"{result['safe_acos']:.1f}%")
        
        # 利润健康度
        health_colors = {
            'healthy': '🟢',
            'caution': '🟡',
            'warning': '🟠',
            'danger': '🔴'
        }
        health_emoji = health_colors.get(result['profit_health'], '⚪')
        st.markdown(f"**利润健康度**: {health_emoji} {result['profit_health']}")
    
    # 利润建议
    suggestion = calculator.get_profit_suggestion(result)
    st.info(f"💡 {suggestion}")
    
    # 保存结果
    st.session_state.product_selection_data['profit_result'] = result


def render_scoring():
    """渲染六维评分"""
    st.markdown("<h3>六维评分</h3>", unsafe_allow_html=True)
    
    data = st.session_state.product_selection_data
    
    if not data.get('profit_result'):
        st.warning("⚠️ 请先完成利润测算")
        return
    
    # 运行评分
    from app.services.product_scoring import ProductScoringService
    scoring = ProductScoringService()
    
    # 构建市场数据
    market_data = {
        'keyword_search_volume': data.get('keyword_search_volume', 0),
        'aba_rank': data.get('aba_rank', 999999),
        'top10_avg_price': data.get('top10_avg_price', 0),
        'top10_avg_reviews': data.get('top10_avg_reviews', 0),
        'top10_avg_rating': data.get('top10_avg_rating', 4.0),
        'top10_avg_monthly_sales': data.get('top10_avg_monthly_sales', 0),
        'main_price_range': data.get('main_price_range', ''),
        'new_product_count': data.get('new_product_count', 0),
        'has_seasonality': data.get('has_seasonality', '否'),
        'has_brand_monopoly': data.get('has_brand_monopoly', '否'),
        'has_compliance_barrier': data.get('has_compliance_barrier', '否'),
        'has_clear_pain_points': data.get('has_clear_pain_points', False),
        'homogeneity_level': data.get('homogeneity_level', '中等'),
        'differentiation_directions': data.get('differentiation_directions', []),
        'return_risk': data.get('return_risk', '中等'),
        'profit_margin': data['profit_result'].get('profit_margin', 0),
        'safe_acos': data['profit_result'].get('safe_acos', 0)
    }
    
    result = scoring.calculate_scores(market_data, data['profit_result'])
    
    # 保存结果
    st.session_state.product_selection_data['scoring_result'] = result
    st.session_state.evaluation_result = result
    
    # 显示总分
    total_score = result['total_score']
    decision = result['decision']
    risk_level = result['risk_level']
    
    # 决策颜色
    decision_colors = {
        'Go': '#059669',
        'Test': '#d97706',
        'Hold': '#6b7280',
        'No-Go': '#dc2626'
    }
    decision_color = decision_colors.get(decision, '#6b7280')
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""
        <div style="text-align: center; padding: 20px; background: #ffffff; border-radius: 10px; border: 0.5px solid rgba(0,0,0,0.08);">
            <div style="font-size: 12px; color: #8e8e93; margin-bottom: 8px;">总评分</div>
            <div style="font-size: 48px; font-weight: 600; color: {decision_color}; line-height: 1;">{total_score:.1f}</div>
            <div style="font-size: 14px; color: #86868b; margin-top: 4px;">/ 100</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div style="text-align: center; padding: 20px; background: #ffffff; border-radius: 10px; border: 0.5px solid rgba(0,0,0,0.08);">
            <div style="font-size: 12px; color: #8e8e93; margin-bottom: 8px;">最终结论</div>
            <div style="font-size: 32px; font-weight: 600; color: {decision_color}; line-height: 1;">{decision}</div>
            <div style="font-size: 12px; color: #86868b; margin-top: 8px;">
                {'可以进入' if decision == 'Go' else '小批量测试' if decision == 'Test' else '暂缓观察' if decision == 'Hold' else '不建议进入'}
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        risk_color = '#dc2626' if risk_level == '高风险' else '#d97706' if risk_level == '中风险' else '#059669'
        st.markdown(f"""
        <div style="text-align: center; padding: 20px; background: #ffffff; border-radius: 10px; border: 0.5px solid rgba(0,0,0,0.08);">
            <div style="font-size: 12px; color: #8e8e93; margin-bottom: 8px;">风险等级</div>
            <div style="font-size: 24px; font-weight: 600; color: {risk_color}; line-height: 1;">{risk_level}</div>
            <div style="font-size: 12px; color: #86868b; margin-top: 8px;">综合评估</div>
        </div>
        """, unsafe_allow_html=True)
    
    # 六维评分详情
    st.markdown("<h4>各维度评分</h4>", unsafe_allow_html=True)
    
    scores = result['scores']
    weights = result['weights']
    
    # 使用两列布局
    col_left, col_right = st.columns(2)
    
    dimensions = [
        ('demand_reality', '需求真实性', '20%'),
        ('market_potential', '市场空间', '15%'),
        ('competition_difficulty', '竞争强度', '20%'),
        ('differentiation_opportunity', '差异化机会', '20%'),
        ('profit_potential', '利润空间', '15%'),
        ('compliance_risk', '合规与风险', '10%')
    ]
    
    for i, (key, name, weight) in enumerate(dimensions):
        score = scores.get(key, 0)
        weighted_score = score * float(weight.replace('%', '')) / 100 * 10
        
        # 进度条颜色
        if score >= 7:
            bar_color = '#059669'
        elif score >= 5:
            bar_color = '#d97706'
        else:
            bar_color = '#dc2626'
        
        with col_left if i % 2 == 0 else col_right:
            st.markdown(f"""
            <div style="margin-bottom: 16px;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 4px;">
                    <span style="font-size: 13px; font-weight: 500; color: #86868b;">{name}</span>
                    <span style="font-size: 13px; color: #86868b;">{score:.1f}/10 · {weight}</span>
                </div>
                <div style="width: 100%; height: 6px; background: rgba(0, 0, 0, 0.06); border-radius: 3px; overflow: hidden;">
                    <div style="width: {score * 10}%; height: 100%; background: {bar_color}; border-radius: 3px; transition: width 0.3s ease;"></div>
                </div>
            </div>
            """, unsafe_allow_html=True)
    
    # 运行 Agent
    if st.button("🚀 运行选品决策官", type="primary"):
        run_product_selection_agent()


def render_decision_report():
    """渲染决策报告"""
    st.markdown("<h3>选品决策报告</h3>", unsafe_allow_html=True)
    
    data = st.session_state.product_selection_data
    result = st.session_state.evaluation_result
    
    if not result:
        st.info("📋 请先完成六维评分")
        return
    
    # 显示报告
    product_name = data.get('product_name', '未命名产品')
    
    st.markdown(f"""
    <div style="background: #ffffff; border: 0.5px solid rgba(0,0,0,0.08); border-radius: 10px; padding: 24px; margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <div>
                <div style="font-size: 18px; font-weight: 600; color: #1d1d1f;">{product_name}</div>
                <div style="font-size: 13px; color: #86868b; margin-top: 4px;">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
            </div>
            <div style="text-align: right;">
                <div style="font-size: 32px; font-weight: 600; color: #2563eb; line-height: 1;">{result['total_score']:.1f}</div>
                <div style="font-size: 12px; color: #8e8e93;">总分 / 100</div>
            </div>
        </div>
        
        <div style="display: flex; gap: 12px; margin-bottom: 16px;">
            <span style="padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600; 
                        background: {'#ecfdf5' if result['decision'] == 'Go' else '#fffbeb' if result['decision'] == 'Test' else '#f3f4f6'};
                        color: {'#059669' if result['decision'] == 'Go' else '#d97706' if result['decision'] == 'Test' else '#6b7280'};
                        border: 1px solid {'#a7f3d0' if result['decision'] == 'Go' else '#fde68a' if result['decision'] == 'Test' else '#e5e7eb'};">
                结论: {result['decision']}
            </span>
            <span style="padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 600;
                        background: {'#fef2f2' if result['risk_level'] == '高风险' else '#fffbeb' if result['risk_level'] == '中风险' else '#ecfdf5'};
                        color: {'#dc2626' if result['risk_level'] == '高风险' else '#d97706' if result['risk_level'] == '中风险' else '#059669'};
                        border: 1px solid {'#fecaca' if result['risk_level'] == '高风险' else '#fde68a' if result['risk_level'] == '中风险' else '#a7f3d0'};">
                风险: {result['risk_level']}
            </span>
        </div>
        
        <div style="font-size: 14px; color: #86868b; line-height: 1.6;">
            {result.get('decision_reason', '暂无决策说明')}
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # 核心机会
    st.markdown("<h4>🎯 核心机会</h4>", unsafe_allow_html=True)
    opportunities = result.get('opportunities', [])
    if opportunities:
        for opp in opportunities:
            st.markdown(f"- {opp}")
    else:
        st.markdown("- 暂无明确机会")
    
    # 核心风险
    st.markdown("<h4>⚠️ 核心风险</h4>", unsafe_allow_html=True)
    risks = result.get('risks', [])
    if risks:
        for risk in risks:
            st.markdown(f"- {risk}")
    else:
        st.markdown("- 暂无明确风险")
    
    # 行动建议
    st.markdown("<h4>📋 行动建议</h4>", unsafe_allow_html=True)
    recommendations = result.get('recommendations', [])
    if recommendations:
        for i, rec in enumerate(recommendations, 1):
            st.markdown(f"{i}. {rec}")
    else:
        st.markdown("1. 暂无明确建议")
    
    # 导出按钮
    st.markdown("<div style='margin: 24px 0;'></div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📄 导出 Markdown 报告", use_container_width=True):
            export_markdown_report()
    with col2:
        if st.button("📊 导出 Excel 报告", use_container_width=True):
            export_excel_report()


def run_product_selection_agent():
    """运行选品决策官 Agent"""
    data = st.session_state.product_selection_data
    
    if not data.get('product_name'):
        st.error("❌ 请先填写产品名称")
        return
    
    # 创建 Agent 并运行
    agent = ProductSelectionAgent()
    
    # 构建产品信息
    product_info = {k: v for k, v in data.items() if k not in ['profit_result', 'scoring_result', 'competitor_data']}
    
    # 构建市场数据
    market_data = {
        'keyword_search_volume': data.get('keyword_search_volume', 0),
        'aba_rank': data.get('aba_rank', 999999),
        'top10_avg_price': data.get('top10_avg_price', 0),
        'top10_avg_reviews': data.get('top10_avg_reviews', 0),
        'top10_avg_rating': data.get('top10_avg_rating', 4.0),
        'top10_avg_monthly_sales': data.get('top10_avg_monthly_sales', 0),
        'main_price_range': data.get('main_price_range', ''),
        'new_product_count': data.get('new_product_count', 0),
        'has_seasonality': data.get('has_seasonality', '否'),
        'has_brand_monopoly': data.get('has_brand_monopoly', '否'),
        'has_compliance_barrier': data.get('has_compliance_barrier', '否'),
        'has_clear_pain_points': data.get('has_clear_pain_points', False),
        'homogeneity_level': data.get('homogeneity_level', '中等'),
        'differentiation_directions': data.get('differentiation_directions', []),
        'return_risk': data.get('return_risk', '中等')
    }
    
    # 竞品数据
    competitor_data = data.get('competitor_data', [])
    
    with st.spinner("🔄 选品决策官正在分析..."):
        result = agent.run(
            product_info=product_info,
            market_data=market_data,
            competitor_data=competitor_data
        )
    
    if result['success']:
        st.success("✅ 选品分析完成！")
        
        # 更新数据库
        db = get_database()
        db.update_agent_status(
            agent_id='product_selection',
            status='已完成',
            current_task=f"完成 {product_info.get('product_name', '产品')} 评估",
            progress=100,
            findings=[
                f"{product_info.get('product_name', '产品')} 总分 {result['scoring_result'].get('total_score', 0):.1f}",
                f"结论: {result['scoring_result'].get('decision', 'Unknown')}",
                f"风险: {result['scoring_result'].get('risk_level', 'Unknown')}"
            ]
        )
        
        # 添加审批记录
        decision = result['scoring_result'].get('decision', '')
        if decision in ['Go', 'Test']:
            db.add_approval(
                source_agent='选品决策官',
                action=f"{'进入' if decision == 'Go' else '小批量测试'}: {product_info.get('product_name', '')}",
                priority='P1' if decision == 'Go' else 'P2',
                target_object=product_info.get('product_name', ''),
                reasoning=f"总分 {result['scoring_result'].get('total_score', 0):.1f}，结论 {decision}",
                risk_level=result['scoring_result'].get('risk_level', 'Unknown')
            )
        
        st.rerun()
    else:
        st.error(f"❌ 分析失败: {result.get('error', '未知错误')}")


def export_markdown_report():
    """导出 Markdown 报告"""
    try:
        from app.services.product_report_generator import ProductReportGenerator
        
        data = st.session_state.product_selection_data
        result = st.session_state.evaluation_result
        
        generator = ProductReportGenerator()
        
        # 构建数据
        product_info = {k: v for k, v in data.items() if k not in ['profit_result', 'scoring_result', 'competitor_data']}
        market_data = {
            'keyword_search_volume': data.get('keyword_search_volume', 0),
            'aba_rank': data.get('aba_rank', 999999),
            'top10_avg_price': data.get('top10_avg_price', 0),
            'top10_avg_reviews': data.get('top10_avg_reviews', 0),
            'top10_avg_rating': data.get('top10_avg_rating', 4.0),
            'top10_avg_monthly_sales': data.get('top10_avg_monthly_sales', 0),
            'main_price_range': data.get('main_price_range', ''),
            'new_product_count': data.get('new_product_count', 0),
            'has_seasonality': data.get('has_seasonality', '否'),
            'has_brand_monopoly': data.get('has_brand_monopoly', '否'),
            'has_compliance_barrier': data.get('has_compliance_barrier', '否')
        }
        profit_data = data.get('profit_result', {})
        competitor_data = data.get('competitor_data', [])
        
        # 添加机会、风险、建议
        scoring_result = {**result}
        scoring_result['opportunities'] = result.get('opportunities', [])
        scoring_result['risks'] = result.get('risks', [])
        scoring_result['recommendations'] = result.get('recommendations', [])
        scoring_result['decision_reason'] = result.get('decision_reason', '')
        
        filepath = generator.generate_markdown_report(
            product_info=product_info,
            market_data=market_data,
            profit_data=profit_data,
            scoring_result=scoring_result,
            competitor_data=competitor_data
        )
        
        st.success(f"✅ Markdown 报告已导出: {filepath}")
        
    except Exception as e:
        st.error(f"❌ 导出失败: {str(e)}")


def export_excel_report():
    """导出 Excel 报告"""
    try:
        from app.services.product_report_generator import ProductReportGenerator
        
        data = st.session_state.product_selection_data
        result = st.session_state.evaluation_result
        
        generator = ProductReportGenerator()
        
        product_info = {k: v for k, v in data.items() if k not in ['profit_result', 'scoring_result', 'competitor_data']}
        market_data = {
            'keyword_search_volume': data.get('keyword_search_volume', 0),
            'aba_rank': data.get('aba_rank', 999999),
            'top10_avg_price': data.get('top10_avg_price', 0),
            'top10_avg_reviews': data.get('top10_avg_reviews', 0),
            'top10_avg_rating': data.get('top10_avg_rating', 4.0),
            'top10_avg_monthly_sales': data.get('top10_avg_monthly_sales', 0),
            'main_price_range': data.get('main_price_range', ''),
            'new_product_count': data.get('new_product_count', 0),
            'has_seasonality': data.get('has_seasonality', '否'),
            'has_brand_monopoly': data.get('has_brand_monopoly', '否'),
            'has_compliance_barrier': data.get('has_compliance_barrier', '否')
        }
        profit_data = data.get('profit_result', {})
        competitor_data = data.get('competitor_data', [])
        
        scoring_result = {**result}
        scoring_result['opportunities'] = result.get('opportunities', [])
        scoring_result['risks'] = result.get('risks', [])
        scoring_result['recommendations'] = result.get('recommendations', [])
        scoring_result['decision_reason'] = result.get('decision_reason', '')
        
        filepath = generator.generate_excel_report(
            product_info=product_info,
            market_data=market_data,
            profit_data=profit_data,
            scoring_result=scoring_result,
            competitor_data=competitor_data
        )
        
        if filepath:
            st.success(f"✅ Excel 报告已导出: {filepath}")
        else:
            st.warning("⚠️ Excel 导出需要安装 pandas 和 openpyxl")
            
    except Exception as e:
        st.error(f"❌ 导出失败: {str(e)}")
