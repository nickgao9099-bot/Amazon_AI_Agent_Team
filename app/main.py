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

# 自定义 CSS 样式 - 专业 SaaS 风格
st.markdown("""
<style>
    /* 隐藏 Streamlit 默认元素 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* 侧边栏样式 */
    [data-testid="stSidebar"] {
        background-color: #f8f9fa;
        min-width: 220px !important;
        max-width: 220px !important;
    }
    [data-testid="stSidebar"] > div:first-child {
        padding-top: 0;
    }
    
    /* 主内容区 */
    .main .block-container {
        padding-top: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
        max-width: 1400px;
    }
    
    /* 标题样式 */
    h1 {
        font-size: 24px;
        font-weight: 600;
        color: #111827;
        letter-spacing: -0.5px;
        margin-bottom: 4px;
    }
    h2 {
        font-size: 18px;
        font-weight: 600;
        color: #111827;
        letter-spacing: -0.3px;
        margin-bottom: 16px;
    }
    h3 {
        font-size: 15px;
        font-weight: 600;
        color: #374151;
        margin-bottom: 12px;
    }
    
    /* 卡片样式 */
    .saas-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 20px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.04);
        transition: box-shadow 0.2s ease;
    }
    .saas-card:hover {
        box-shadow: 0 4px 6px rgba(0,0,0,0.06);
    }
    
    /* 指标卡片 */
    .metric-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 20px;
        text-align: left;
    }
    .metric-card .metric-icon {
        font-size: 20px;
        margin-bottom: 8px;
    }
    .metric-card .metric-value {
        font-size: 32px;
        font-weight: 600;
        color: #111827;
        line-height: 1;
        letter-spacing: -1px;
    }
    .metric-card .metric-label {
        font-size: 13px;
        color: #6b7280;
        margin-top: 6px;
        font-weight: 500;
    }
    .metric-card .metric-desc {
        font-size: 12px;
        color: #9ca3af;
        margin-top: 4px;
    }
    
    /* 状态标签 */
    .status-badge {
        display: inline-flex;
        align-items: center;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 500;
        gap: 4px;
    }
    .status-running { background: #eff6ff; color: #2563eb; border: 1px solid #bfdbfe; }
    .status-completed { background: #ecfdf5; color: #059669; border: 1px solid #a7f3d0; }
    .status-confirm { background: #fffbeb; color: #d97706; border: 1px solid #fde68a; }
    .status-error { background: #fef2f2; color: #dc2626; border: 1px solid #fecaca; }
    .status-waiting { background: #f3f4f6; color: #6b7280; border: 1px solid #e5e7eb; }
    .status-idle { background: #f9fafb; color: #9ca3af; border: 1px solid #e5e7eb; }
    .status-dev { background: #f5f3ff; color: #7c3aed; border: 1px solid #ddd6fe; }
    
    /* Agent 卡片 */
    .agent-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 18px;
        transition: all 0.2s ease;
    }
    .agent-card:hover {
        border-color: #bfdbfe;
        box-shadow: 0 4px 6px rgba(0,0,0,0.06);
    }
    .agent-card .agent-header {
        display: flex;
        align-items: center;
        gap: 10px;
        margin-bottom: 12px;
    }
    .agent-card .agent-icon {
        width: 36px;
        height: 36px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 16px;
        background: #f3f4f6;
    }
    .agent-card .agent-name {
        font-size: 14px;
        font-weight: 600;
        color: #111827;
    }
    .agent-card .agent-role {
        font-size: 12px;
        color: #6b7280;
    }
    .agent-card .agent-task {
        font-size: 13px;
        color: #374151;
        margin: 8px 0;
        line-height: 1.5;
    }
    .agent-card .agent-findings {
        font-size: 12px;
        color: #6b7280;
        margin-top: 8px;
        padding-top: 8px;
        border-top: 1px solid #f3f4f6;
    }
    
    /* 进度条 */
    .progress-bar {
        width: 100%;
        height: 4px;
        background: #e5e7eb;
        border-radius: 2px;
        overflow: hidden;
        margin-top: 8px;
    }
    .progress-bar .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #2563eb, #3b82f6);
        border-radius: 2px;
        transition: width 0.3s ease;
    }
    
    /* 表格样式 */
    .saas-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 13px;
    }
    .saas-table th {
        background: #f9fafb;
        padding: 10px 12px;
        text-align: left;
        font-weight: 600;
        color: #374151;
        border-bottom: 1px solid #e5e7eb;
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .saas-table td {
        padding: 12px;
        border-bottom: 1px solid #f3f4f6;
        color: #374151;
    }
    .saas-table tr:hover td {
        background: #f9fafb;
    }
    
    /* 时间线 */
    .timeline {
        position: relative;
        padding-left: 24px;
    }
    .timeline::before {
        content: '';
        position: absolute;
        left: 6px;
        top: 0;
        bottom: 0;
        width: 2px;
        background: #e5e7eb;
    }
    .timeline-item {
        position: relative;
        padding-bottom: 16px;
    }
    .timeline-item::before {
        content: '';
        position: absolute;
        left: -22px;
        top: 4px;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #d1d5db;
        border: 2px solid white;
    }
    .timeline-item.active::before {
        background: #2563eb;
    }
    .timeline-time {
        font-size: 12px;
        color: #9ca3af;
        font-weight: 500;
    }
    .timeline-text {
        font-size: 13px;
        color: #374151;
        margin-top: 2px;
    }
    
    /* 按钮样式 */
    .btn-primary {
        background: linear-gradient(135deg, #2563eb 0%, #3b82f6 100%);
        color: white;
        border: none;
        padding: 10px 24px;
        border-radius: 8px;
        font-size: 14px;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.15s ease;
        box-shadow: 0 2px 8px rgba(37,99,235,0.25);
    }
    .btn-primary:hover {
        box-shadow: 0 4px 12px rgba(37,99,235,0.35);
        transform: translateY(-1px);
    }
    
    /* 空状态 */
    .empty-state {
        text-align: center;
        padding: 48px 24px;
        color: #9ca3af;
    }
    .empty-state .empty-icon {
        font-size: 40px;
        margin-bottom: 12px;
        opacity: 0.5;
    }
    .empty-state .empty-title {
        font-size: 15px;
        font-weight: 500;
        color: #6b7280;
        margin-bottom: 4px;
    }
    .empty-state .empty-desc {
        font-size: 13px;
        color: #9ca3af;
    }
    
    /* 简报卡片 */
    .briefing-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 20px;
    }
    .briefing-card .briefing-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 16px;
    }
    .briefing-card .briefing-title {
        font-size: 16px;
        font-weight: 600;
        color: #111827;
    }
    .briefing-card .briefing-date {
        font-size: 12px;
        color: #9ca3af;
    }
    .briefing-item {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        padding: 10px 0;
        border-bottom: 1px solid #f3f4f6;
    }
    .briefing-item:last-child {
        border-bottom: none;
    }
    .briefing-item .briefing-icon {
        font-size: 16px;
        flex-shrink: 0;
        margin-top: 1px;
    }
    .briefing-item .briefing-text {
        font-size: 14px;
        color: #374151;
        line-height: 1.5;
    }
    .briefing-item .briefing-tag {
        font-size: 11px;
        padding: 2px 8px;
        border-radius: 4px;
        font-weight: 500;
        margin-left: auto;
        flex-shrink: 0;
    }
    
    /* 导航分组 */
    .nav-group {
        margin-bottom: 4px;
    }
    .nav-group-label {
        font-size: 11px;
        font-weight: 600;
        color: #9ca3af;
        text-transform: uppercase;
        letter-spacing: 0.5px;
        padding: 12px 16px 6px;
    }
    .nav-item {
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 8px 16px;
        margin: 2px 8px;
        border-radius: 6px;
        font-size: 13px;
        color: #4b5563;
        cursor: pointer;
        transition: all 0.15s ease;
        border: none;
        background: none;
        width: calc(100% - 16px);
        text-align: left;
        font-family: inherit;
    }
    .nav-item:hover {
        background: #f3f4f6;
        color: #111827;
    }
    .nav-item.active {
        background: #eff6ff;
        color: #2563eb;
        font-weight: 500;
    }
    .nav-item .nav-icon {
        font-size: 16px;
        width: 20px;
        text-align: center;
    }
    .nav-item .nav-status {
        margin-left: auto;
        font-size: 10px;
        padding: 1px 6px;
        border-radius: 10px;
        background: #f3f4f6;
        color: #9ca3af;
    }
    
    /* 侧边栏底部 */
    .sidebar-footer {
        position: fixed;
        bottom: 0;
        width: 220px;
        padding: 12px 16px;
        background: #f8f9fa;
        border-top: 1px solid #e5e7eb;
        font-size: 11px;
        color: #9ca3af;
    }
    .sidebar-footer .system-name {
        font-weight: 600;
        color: #6b7280;
        margin-bottom: 2px;
    }
    .sidebar-footer .system-version {
        font-size: 10px;
    }
</style>
""", unsafe_allow_html=True)


def main():
    """主函数"""
    
    # ==================== 侧边栏导航 ====================
    with st.sidebar:
        # Logo
        st.markdown("""
        <div style="padding: 16px 16px 8px;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 32px; height: 32px; background: linear-gradient(135deg, #2563eb, #3b82f6); 
                            border-radius: 8px; display: flex; align-items: center; justify-content: center;
                            color: white; font-size: 15px; font-weight: 600;">✦</div>
                <div>
                    <div style="font-size: 15px; font-weight: 600; color: #111827;">AI 运营作战室</div>
                    <div style="font-size: 11px; color: #9ca3af;">Amazon 运营工作台</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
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
        from app.pages.dashboard import render_dashboard
        render_dashboard()
    elif current_page == "agent_status":
        render_agent_status_page()
    elif current_page == "ads_agent":
        from app.pages.ads_agent import render_ads_agent_page
        render_ads_agent_page()
    elif current_page == "profit_agent":
        from app.pages.profit_agent import render_profit_agent_page
        render_profit_agent_page()
    elif current_page == "competitor_agent":
        from app.pages.competitor_agent import render_competitor_agent_page
        render_competitor_agent_page()
    elif current_page == "listing_agent":
        from app.pages.listing_agent import render_listing_agent_page
        render_listing_agent_page()
    elif current_page == "review_agent":
        from app.pages.review_agent import render_review_agent_page
        render_review_agent_page()
    elif current_page == "product_selection":
        from app.pages.product_selection_agent import render_product_selection_page
        render_product_selection_page()
    elif current_page == "director_agent":
        from app.pages.director_agent import render_director_agent_page
        render_director_agent_page()
    elif current_page == "approval_center":
        from app.pages.approval_center import render_approval_center_page
        render_approval_center_page()
    elif current_page == "settings":
        from app.pages.settings import render_settings_page
        render_settings_page()
    elif current_page == "market_opportunities":
        from app.pages.market_opportunities import render_market_opportunities_page
        render_market_opportunities_page()
    elif current_page == "product_reports":
        from app.pages.product_reports import render_product_reports_page
        render_product_reports_page()
    elif current_page == "report_center":
        from app.pages.report_center import render_report_center_page
        render_report_center_page()
    else:
        from app.pages.dashboard import render_dashboard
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
        <p style="color: #9ca3af; font-size: 15px;">该模块正在开发中，即将上线</p>
        <p style="color: #d1d5db; font-size: 13px; margin-top: 8px;">预计发布时间：2026年Q2</p>
    </div>
    """, unsafe_allow_html=True)


def render_agent_status_page():
    """渲染 AI 员工状态页面"""
    from app.services.database import get_database
    db = get_database()
    
    st.markdown("<h1>AI 员工状态</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: #6b7280; font-size: 14px; margin-bottom: 24px;'>查看所有 AI 员工的实时工作状态和任务进度</p>", unsafe_allow_html=True)
    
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
