"""
Amazon AI Agent Team - 主程序入口
运行方式: streamlit run app/main.py
"""

import streamlit as st
import os
import sys

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# 页面配置
st.set_page_config(
    page_title="Amazon AI 运营作战室",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 自定义 CSS — Apple 浅色风格
st.markdown("""
<style>
    * { font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Helvetica Neue', sans-serif; }
    
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .stApp { background: #f5f5f7; }
    
    /* ===== 侧边栏 — 磨砂玻璃 ===== */
    [data-testid="stSidebar"] {
        background: rgba(245, 245, 247, 0.8);
        border-right: 0.5px solid rgba(0,0,0,0.08);
        min-width: 220px !important;
        max-width: 220px !important;
        backdrop-filter: saturate(180%) blur(20px);
        -webkit-backdrop-filter: saturate(180%) blur(20px);
    }
    [data-testid="stSidebar"] > div:first-child { padding-top: 0; }
    
    .main .block-container {
        padding-top: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 1400px;
    }
    
    /* ===== 文字 ===== */
    .stMarkdown, .stMarkdown p, .stMarkdown li { color: #86868b !important; }
    
    h1 { font-size: 28px !important; font-weight: 600 !important; color: #1d1d1f !important; letter-spacing: -0.02em; margin-bottom: 6px; }
    h2 { font-size: 20px !important; font-weight: 600 !important; color: #1d1d1f !important; letter-spacing: -0.01em; margin-bottom: 16px; }
    h3 { font-size: 16px !important; font-weight: 600 !important; color: #1d1d1f !important; margin-bottom: 12px; }
    
    hr { border-color: rgba(0,0,0,0.06) !important; margin: 12px 0 !important; }
    
    /* ===== 卡片 ===== */
    .saas-card {
        background: #ffffff;
        border: none;
        border-radius: 18px;
        padding: 24px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        transition: box-shadow 0.2s ease;
    }
    .saas-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
    
    .metric-card {
        background: #ffffff;
        border: none;
        border-radius: 18px;
        padding: 24px;
        text-align: left;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        transition: box-shadow 0.2s ease;
    }
    .metric-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
    .metric-card .metric-icon { font-size: 20px; margin-bottom: 10px; }
    .metric-card .metric-value { font-size: 34px; font-weight: 600; color: #1d1d1f; line-height: 1; letter-spacing: -0.02em; }
    .metric-card .metric-label { font-size: 13px; color: #86868b; margin-top: 8px; font-weight: 400; }
    .metric-card .metric-desc { font-size: 12px; color: #aeaeb2; margin-top: 4px; }
    
    /* ===== 状态标签 ===== */
    .status-badge { display: inline-flex; align-items: center; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 500; gap: 4px; }
    .status-running { background: rgba(0, 113, 227, 0.12); color: #0071e3; }
    .status-completed { background: rgba(52, 199, 89, 0.12); color: #34c759; }
    .status-confirm { background: rgba(255, 159, 10, 0.12); color: #ff9f0a; }
    .status-error { background: rgba(255, 59, 48, 0.12); color: #ff3b30; }
    .status-waiting { background: rgba(142, 142, 147, 0.12); color: #8e8e93; }
    .status-idle { background: rgba(142, 142, 147, 0.08); color: #aeaeb2; }
    .status-dev { background: rgba(175, 82, 222, 0.12); color: #af52de; }
    
    /* ===== Agent 卡片 ===== */
    .agent-card {
        background: #ffffff;
        border: none;
        border-radius: 18px;
        padding: 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        transition: box-shadow 0.2s ease;
    }
    .agent-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
    .agent-card .agent-header { display: flex; align-items: center; gap: 10px; margin-bottom: 12px; }
    .agent-card .agent-icon {
        width: 36px; height: 36px; border-radius: 10px;
        display: flex; align-items: center; justify-content: center;
        font-size: 16px; background: #f5f5f7;
    }
    .agent-card .agent-name { font-size: 15px; font-weight: 600; color: #1d1d1f; }
    .agent-card .agent-role { font-size: 12px; color: #8e8e93; }
    .agent-card .agent-task { font-size: 13px; color: #86868b; margin: 8px 0; line-height: 1.5; }
    .agent-card .agent-findings { font-size: 12px; color: #8e8e93; margin-top: 8px; padding-top: 8px; border-top: 0.5px solid rgba(0,0,0,0.04); }
    
    /* ===== 进度条 ===== */
    .progress-bar { width: 100%; height: 5px; background: #e5e5ea; border-radius: 3px; overflow: hidden; margin-top: 10px; }
    .progress-bar .progress-fill { height: 100%; background: #0071e3; border-radius: 3px; transition: width 0.4s ease; }
    
    /* ===== 表格 ===== */
    .saas-table { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; }
    .saas-table th {
        background: #ffffff; padding: 12px 14px; text-align: left;
        font-weight: 600; color: #1d1d1f;
        border-bottom: 0.5px solid rgba(0,0,0,0.08);
        font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px;
    }
    .saas-table td { padding: 14px; border-bottom: 0.5px solid rgba(0,0,0,0.04); color: #86868b; }
    .saas-table tr:hover td { background: rgba(0,0,0,0.01); }
    
    /* ===== 时间线 ===== */
    .timeline { position: relative; padding-left: 24px; }
    .timeline::before { content: ''; position: absolute; left: 6px; top: 0; bottom: 0; width: 1px; background: rgba(0,0,0,0.1); }
    .timeline-item { position: relative; padding-bottom: 16px; }
    .timeline-item::before { content: ''; position: absolute; left: -22px; top: 4px; width: 8px; height: 8px; border-radius: 50%; background: #c7c7cc; border: 2px solid #f5f5f7; }
    .timeline-item.active::before { background: #0071e3; }
    .timeline-time { font-size: 12px; color: #aeaeb2; font-weight: 500; }
    .timeline-text { font-size: 13px; color: #86868b; margin-top: 2px; }
    
    /* ===== 按钮 ===== */
    .btn-primary { background: #0071e3; color: #ffffff; border: none; padding: 10px 24px; border-radius: 980px; font-size: 14px; font-weight: 500; cursor: pointer; transition: background 0.15s ease; }
    .btn-primary:hover { background: #0077ed; }
    
    .stButton > button {
        background: rgba(0,0,0,0.04) !important; border: none !important;
        border-radius: 980px !important; color: #1d1d1f !important;
        font-weight: 500 !important; transition: background 0.15s ease !important;
    }
    .stButton > button:hover { background: rgba(0,0,0,0.08) !important; }
    .stButton > button[kind="primary"] {
        background: #0071e3 !important; border: none !important;
        color: #ffffff !important; font-weight: 500 !important;
    }
    .stButton > button[kind="primary"]:hover { background: #0077ed !important; }
    
    /* ===== 输入框 ===== */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stTextArea > div > div > textarea {
        background: #ffffff !important; border: 0.5px solid rgba(0,0,0,0.12) !important;
        border-radius: 12px !important; color: #1d1d1f !important; caret-color: #0071e3 !important;
    }
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus {
        border-color: #0071e3 !important; box-shadow: 0 0 0 3px rgba(0,113,227,0.15) !important;
    }
    .stSelectbox > div > div {
        background: #ffffff !important; border: 0.5px solid rgba(0,0,0,0.12) !important;
        border-radius: 12px !important; color: #1d1d1f !important;
    }
    .stFileUploader > div {
        border: 1px dashed rgba(0,0,0,0.12) !important; border-radius: 16px !important; background: #ffffff !important;
    }
    
    /* ===== Tabs ===== */
    .stTabs [data-baseweb="tab"] { color: #8e8e93 !important; }
    .stTabs [aria-selected="true"] { color: #1d1d1f !important; border-bottom-color: #0071e3 !important; }
    
    /* ===== 空状态 ===== */
    .empty-state { text-align: center; padding: 60px 24px; }
    .empty-state .empty-icon { font-size: 40px; margin-bottom: 12px; opacity: 0.3; }
    .empty-state .empty-title { font-size: 16px; font-weight: 500; color: #86868b; margin-bottom: 4px; }
    .empty-state .empty-desc { font-size: 13px; color: #aeaeb2; }
    
    /* ===== 简报卡片 ===== */
    .briefing-card {
        background: #ffffff; border: none; border-radius: 18px; padding: 28px;
        margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .briefing-card .briefing-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
    .briefing-card .briefing-title { font-size: 17px; font-weight: 600; color: #1d1d1f; }
    .briefing-card .briefing-date { font-size: 12px; color: #aeaeb2; }
    .briefing-item { display: flex; align-items: flex-start; gap: 10px; padding: 12px 0; border-bottom: 0.5px solid rgba(0,0,0,0.04); }
    .briefing-item:last-child { border-bottom: none; }
    .briefing-item .briefing-icon { font-size: 16px; flex-shrink: 0; margin-top: 1px; }
    .briefing-item .briefing-text { font-size: 14px; color: #86868b; line-height: 1.5; }
    .briefing-item .briefing-tag { font-size: 11px; padding: 2px 8px; border-radius: 20px; font-weight: 500; margin-left: auto; flex-shrink: 0; }
    
    /* ===== 导航 ===== */
    .nav-group { margin-bottom: 4px; }
    .nav-group-label { font-size: 11px; font-weight: 600; color: #8e8e93; text-transform: none; letter-spacing: 0; padding: 14px 16px 6px; }
    .nav-item {
        display: flex; align-items: center; gap: 10px; padding: 8px 14px; margin: 1px 8px;
        border-radius: 8px; font-size: 13px; color: #86868b; cursor: pointer;
        transition: all 0.12s ease; border: none; background: none;
        width: calc(100% - 16px); text-align: left; font-family: inherit;
    }
    .nav-item:hover { background: rgba(0,0,0,0.04); color: #1d1d1f; }
    .nav-item.active { background: rgba(0,113,227,0.1); color: #0071e3; font-weight: 500; }
    .nav-item .nav-icon { font-size: 16px; width: 20px; text-align: center; }
    .nav-item .nav-status { margin-left: auto; font-size: 10px; padding: 1px 6px; border-radius: 10px; background: rgba(0,113,227,0.1); color: #0071e3; }
    
    /* ===== 侧边栏底部 ===== */
    .sidebar-footer {
        position: fixed; bottom: 0; width: 220px; padding: 14px 16px;
        background: rgba(245,245,247,0.85); border-top: 0.5px solid rgba(0,0,0,0.06);
        font-size: 11px; color: #8e8e93; backdrop-filter: blur(20px);
    }
    .sidebar-footer .system-name { font-weight: 500; color: #86868b; margin-bottom: 2px; }
    .sidebar-footer .system-version { font-size: 10px; color: #c7c7cc; }
    
    /* ===== Alert ===== */
    .stAlert {
        background: #ffffff !important; border: 0.5px solid rgba(0,0,0,0.08) !important;
        border-radius: 14px !important; color: #1d1d1f !important;
    }
    
    .streamlit-expanderHeader { background: #ffffff !important; border-radius: 12px !important; color: #1d1d1f !important; border: none !important; }
    
    [data-testid="stMetricValue"] { color: #1d1d1f !important; font-weight: 600 !important; }
    [data-testid="stMetricLabel"] { color: #8e8e93 !important; }
    [data-testid="stMetricDelta"] { color: #34c759 !important; }
    
    .stDataFrame { border: none !important; border-radius: 14px !important; overflow: hidden !important; }
    
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.15); border-radius: 3px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(0,0,0,0.25); }
</style>
""", unsafe_allow_html=True)






def main():
    """主函数"""
    
    # ==================== 侧边栏导航 ====================
    with st.sidebar:
        # Logo - 正派电商
        st.markdown("<div style='text-align: center; padding: 20px 0 10px;'>", unsafe_allow_html=True)
        st.image(os.path.join(project_root, "app", "assets", "logo.png"), width=130)
        st.markdown("""
            <div style="margin-top: 10px;">
                <div style="font-size: 16px; font-weight: 600; color: #e2e8f0; letter-spacing: 1px;">AI 运营作战室</div>
                <div style="font-size: 11px; color: #64748b; margin-top: 2px;">Amazon 运营工作台</div>
            </div>
            """, unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)
        
        st.markdown("---")
        
        # 默认页面
        if 'current_page' not in st.session_state:
            st.session_state.current_page = 'dashboard'
        
        # 导航分组
        nav_groups = {
            "AI 运营中心": {
                "dashboard": ("✦", "AI 运营作战室"),
                "agent_status": ("👥", "AI 员工状态"),
            },
            "日常运营": {
                "ads_agent": ("📊", "广告分析师"),
                "profit_agent": ("💰", "利润风控员"),
                "competitor_agent": ("🔍", "竞品情报员"),
                "listing_agent": ("📝", "Listing 策略师"),
                "review_agent": ("💬", "评论洞察员"),
            },
            "增长决策": {
                "product_selection": ("🎯", "选品决策官"),
                "market_opportunities": ("📈", "市场机会库"),
                "product_reports": ("📋", "产品评估报告"),
            },
            "管理中心": {
                "director_agent": ("🎖️", "运营总参谋"),
                "approval_center": ("✅", "审批中心"),
                "report_center": ("📑", "报告中心"),
                "settings": ("⚙️", "系统设置"),
            }
        }
        
        # 渲染导航
        for group_name, pages in nav_groups.items():
            st.markdown(f'<div class="nav-group-label">{group_name}</div>', unsafe_allow_html=True)
            for page_key, (icon, page_name) in pages.items():
                is_active = st.session_state.current_page == page_key
                btn_type = "primary" if is_active else "secondary"
                
                # Agent 状态标记
                agent_pages = ['ads_agent', 'profit_agent', 'competitor_agent', 
                             'listing_agent', 'review_agent', 'product_selection', 'director_agent']
                status_tag = '<span class="nav-status">AI</span>' if page_key in agent_pages else ''
                
                if st.button(
                    f"{icon} {page_name}",
                    key=f"nav_{page_key}",
                    use_container_width=True,
                    type=btn_type
                ):
                    st.session_state.current_page = page_key
                    st.rerun()
        
        # 侧边栏底部
        st.markdown("""
        <div class="sidebar-footer">
            <div class="system-name">Amazon AI Agent Team</div>
            <div class="system-version">v0.3.0 · 本地运行中</div>
        </div>
        """, unsafe_allow_html=True)
    
    # ==================== 页面路由 ====================
    current_page = st.session_state.current_page
    
    if current_page == "dashboard":
        from app.page_modules.dashboard import render_dashboard
        render_dashboard()
    elif current_page == "agent_status":
        render_agent_status_page()
    elif current_page == "ads_agent":
        from app.page_modules.ads_agent import render_ads_agent_page
        render_ads_agent_page()
    elif current_page == "profit_agent":
        from app.page_modules.profit_agent import render_profit_agent_page
        render_profit_agent_page()
    elif current_page == "competitor_agent":
        from app.page_modules.competitor_agent import render_competitor_agent_page
        render_competitor_agent_page()
    elif current_page == "listing_agent":
        from app.page_modules.listing_agent import render_listing_agent_page
        render_listing_agent_page()
    elif current_page == "review_agent":
        from app.page_modules.review_agent import render_review_agent_page
        render_review_agent_page()
    elif current_page == "product_selection":
        from app.page_modules.product_selection_agent import render_product_selection_page
        render_product_selection_page()
    elif current_page == "director_agent":
        from app.page_modules.director_agent import render_director_agent_page
        render_director_agent_page()
    elif current_page == "approval_center":
        from app.page_modules.approval_center import render_approval_center_page
        render_approval_center_page()
    elif current_page == "settings":
        from app.page_modules.settings import render_settings_page
        render_settings_page()
    elif current_page == "market_opportunities":
        from app.page_modules.market_opportunities import render_market_opportunities_page
        render_market_opportunities_page()
    elif current_page == "product_reports":
        from app.page_modules.product_reports import render_product_reports_page
        render_product_reports_page()
    elif current_page == "report_center":
        from app.page_modules.report_center import render_report_center_page
        render_report_center_page()
    else:
        from app.page_modules.dashboard import render_dashboard
        render_dashboard()


def render_dev_page(page_key):
    """渲染开发中页面"""
    page_names = {
        'competitor_agent': '竞品情报员',
        'listing_agent': 'Listing 策略师',
        'review_agent': '评论洞察员',
        'market_opportunities': '市场机会库',
        'product_reports': '产品评估报告',
        'report_center': '报告中心'
    }
    name = page_names.get(page_key, '功能模块')
    
    st.markdown(f"""
    <div style="text-align: center; padding: 80px 24px;">
        <div style="font-size: 48px; margin-bottom: 16px;">🚧</div>
        <h1 style="font-size: 24px; margin-bottom: 8px;">{name}</h1>
        <p style="color: #64748b; font-size: 15px;">该模块正在开发中，即将上线</p>
        <p style="color: #475569; font-size: 13px; margin-top: 8px;">预计发布时间：2026年Q2</p>
    </div>
    """, unsafe_allow_html=True)


def render_agent_status_page():
    """渲染 AI 员工状态页面"""
    from app.services.database import get_database
    db = get_database()
    
    st.markdown("<h1>AI 员工状态</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #94a3b8; font-size: 14px; margin-bottom: 24px;'>查看所有 AI 员工的实时工作状态和任务进度</p>", unsafe_allow_html=True)
    
    agents = db.get_all_agent_status()
    
    if not agents:
        st.info("暂无 AI 员工数据")
        return
    
    # 状态统计
    status_counts = {}
    for agent in agents:
        status = agent.get('status', '等待数据')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    cols = st.columns(len(status_counts) if status_counts else 1)
    for i, (status, count) in enumerate(status_counts.items()):
        with cols[i]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-value">{count}</div>
                <div class="metric-label">{status}</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<div style='margin: 24px 0;'></div>", unsafe_allow_html=True)
    
    # Agent 详情
    for agent in agents:
        status = agent.get('status', '等待数据')
        progress = agent.get('progress', 0)
        findings = agent.get('findings', '[]')
        
        # 解析 findings
        import json
        try:
            if isinstance(findings, str):
                findings_list = json.loads(findings)
            else:
                findings_list = findings
        except:
            findings_list = []
        
        status_class = {
            '运行中': 'status-running',
            '已完成': 'status-completed',
            '需要确认': 'status-confirm',
            '异常': 'status-error',
            '等待数据': 'status-waiting',
            '空闲': 'status-idle',
            '开发中': 'status-dev'
        }.get(status, 'status-waiting')
        
        findings_text = "<br>".join([f"• {f}" for f in findings_list[:3]]) if findings_list else "暂无发现"
        
        st.markdown(f"""
        <div class="agent-card">
            <div class="agent-header">
                <div class="agent-icon">🤖</div>
                <div style="flex: 1;">
                    <div class="agent-name">{agent.get('agent_name', 'Unknown')}</div>
                    <div class="agent-role">{agent.get('role', '')}</div>
                </div>
                <span class="status-badge {status_class}">{status}</span>
            </div>
            <div class="agent-task">{agent.get('current_task', '暂无任务') or '暂无任务'}</div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {progress}%"></div>
            </div>
            <div class="agent-findings">{findings_text}</div>
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
