"""
AI 运营作战室 - 首页
专业的 AI 运营指挥中心
"""

import streamlit as st
from datetime import datetime
import json

from app.services.database import get_database


def render_dashboard():
    """渲染 AI 运营作战室首页"""
    
    db = get_database()
    
    # 页面标题
    st.markdown("""
    <div style="margin-bottom: 24px;">
        <h1>Amazon AI 运营作战室</h1>
        <p style="color: #86868b; font-size: 14px; margin-top: 4px;">
            让 AI 员工持续巡检广告、利润、竞品、Listing 与新品机会，输出可执行建议
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # ==================== 开始今日巡检按钮 ====================
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("▶ 开始今日巡检", type="primary", use_container_width=True):
            run_daily_inspection(db)
    with col2:
        st.markdown("""
        <div style="display: flex; gap: 8px; align-items: center; margin-top: 8px;">
            <span style="font-size: 12px; color: #8e8e93;">上次巡检：2026-05-08 09:15</span>
            <span style="font-size: 12px; color: #aeaeb2;">|</span>
            <span style="font-size: 12px; color: #8e8e93;">3 个 Agent 已完成</span>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<div style='margin: 8px 0;'></div>", unsafe_allow_html=True)
    
    # ==================== 第一模块：今日老板简报 ====================
    render_boss_briefing(db)
    
    # ==================== 第二模块：核心指标卡 ====================
    render_core_metrics(db)
    
    # ==================== 第三模块：AI 员工状态卡片 ====================
    render_agent_cards(db)
    
    # ==================== 第四模块：待审批动作 ====================
    render_pending_approvals(db)
    
    # ==================== 第五模块：最新任务日志 ====================
    render_task_logs(db)


def render_boss_briefing(db):
    """渲染今日老板简报"""
    st.markdown("<h2>📋 今日老板简报</h2>", unsafe_allow_html=True)
    
    # 获取今日数据（使用 mock 数据）
    has_data = True  # 实际应根据数据库判断
    
    if not has_data:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-icon">📋</div>
            <div class="empty-title">今日还没有运行分析任务</div>
            <div class="empty-desc">请上传广告报表、录入产品机会，或点击「开始今日巡检」</div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # 简报内容
    st.markdown("""
    <div class="briefing-card">
        <div class="briefing-header">
            <div class="briefing-title">2026年5月8日 · 运营简报</div>
            <div class="briefing-date">生成时间 09:15</div>
        </div>
        <div class="briefing-item">
            <span class="briefing-icon">🔴</span>
            <span class="briefing-text">广告分析师发现 12 个异常搜索词，建议立即审查</span>
            <span class="briefing-tag" style="background: rgba(255,59,48,0.12); color: #ff3b30;">高优先级</span>
        </div>
        <div class="briefing-item">
            <span class="briefing-icon">🟡</span>
            <span class="briefing-text">利润风控员发现 2 个 SKU 毛利风险，ACoS 超出安全线</span>
            <span class="briefing-tag" style="background: rgba(255,159,10,0.12); color: #ff9f0a;">中优先级</span>
        </div>
        <div class="briefing-item">
            <span class="briefing-icon">🟢</span>
            <span class="briefing-text">选品决策官发现 1 个 Test 级别产品机会：Ice Ball Mold</span>
            <span class="briefing-tag" style="background: rgba(52,199,89,0.12); color: #34c759;">新机会</span>
        </div>
        <div class="briefing-item">
            <span class="briefing-icon">🔵</span>
            <span class="briefing-text">运营总参谋生成 5 条老板动作建议，待确认</span>
            <span class="briefing-tag" style="background: rgba(0,113,227,0.12); color: #0071e3;">待审批</span>
        </div>
        <div class="briefing-item">
            <span class="briefing-icon">⚪</span>
            <span class="briefing-text">今日无新增评论风险，评论洞察员状态正常</span>
            <span class="briefing-tag" style="background: rgba(100,116,139,0.1); color: #86868b;">正常</span>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_core_metrics(db):
    """渲染核心指标卡"""
    
    # 获取统计数据
    stats = db.get_dashboard_stats()
    
    # Mock 数据补充
    metrics = [
        {
            'icon': '▶️',
            'value': stats.get('today_tasks', 3),
            'label': '今日运行任务',
            'desc': '3 个 Agent 已完成分析'
        },
        {
            'icon': '⚠️',
            'value': stats.get('issues_found', 12),
            'label': '发现问题',
            'desc': '广告 + 利润 + 选品'
        },
        {
            'icon': '⏸️',
            'value': stats.get('pending_approvals', 5),
            'label': '待审批动作',
            'desc': '需要老板确认'
        },
        {
            'icon': '📑',
            'value': stats.get('today_reports', 2),
            'label': '已生成报告',
            'desc': '今日新增报告'
        },
        {
            'icon': '🎯',
            'value': '1',
            'label': '新增产品机会',
            'desc': '选品决策官发现'
        }
    ]
    
    cols = st.columns(5)
    for i, metric in enumerate(metrics):
        with cols[i]:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-icon">{metric['icon']}</div>
                <div class="metric-value">{metric['value']}</div>
                <div class="metric-label">{metric['label']}</div>
                <div class="metric-desc">{metric['desc']}</div>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown("<div style='margin: 8px 0;'></div>", unsafe_allow_html=True)


def render_agent_cards(db):
    """渲染 AI 员工状态卡片"""
    st.markdown("<h2>👥 AI 员工状态</h2>", unsafe_allow_html=True)
    
    # 获取所有 Agent 状态
    agents = db.get_all_agent_status()
    
    # 如果没有数据，初始化 mock 数据
    if not agents or len(agents) < 7:
        init_mock_agents(db)
        agents = db.get_all_agent_status()
    
    # 状态样式映射
    status_config = {
        '运行中': ('status-running', '🔵'),
        '已完成': ('status-completed', '✅'),
        '需要确认': ('status-confirm', '⚠️'),
        '异常': ('status-error', '❌'),
        '等待数据': ('status-waiting', '⏳'),
        '空闲': ('status-idle', '💤'),
        '开发中': ('status-dev', '🚧')
    }
    
    # 按 4 列布局
    cols = st.columns(4)
    for i, agent in enumerate(agents):
        with cols[i % 4]:
            status = agent.get('status', '等待数据')
            status_class, status_icon = status_config.get(status, ('status-waiting', '⏳'))
            progress = agent.get('progress', 0)
            
            # 解析 findings
            findings = agent.get('findings', '[]')
            try:
                if isinstance(findings, str):
                    findings_list = json.loads(findings)
                else:
                    findings_list = findings
            except:
                findings_list = []
            
            findings_text = "<br>".join([f"• {f}" for f in findings_list[:2]]) if findings_list else "暂无发现"
            
            st.markdown(f"""
            <div class="agent-card">
                <div class="agent-header">
                    <div class="agent-icon">{status_icon}</div>
                    <div style="flex: 1;">
                        <div class="agent-name">{agent.get('agent_name', 'Unknown')}</div>
                        <div class="agent-role">{agent.get('role', '')}</div>
                    </div>
                </div>
                <div style="margin-bottom: 8px;">
                    <span class="status-badge {status_class}">{status}</span>
                </div>
                <div class="agent-task">{agent.get('current_task', '暂无任务') or '暂无任务'}</div>
                <div class="progress-bar">
                    <div class="progress-fill" style="width: {progress}%"></div>
                </div>
                <div class="agent-findings">{findings_text}</div>
            </div>
            """, unsafe_allow_html=True)


def render_pending_approvals(db):
    """渲染待审批动作"""
    st.markdown("<h2>⏸️ 待审批动作</h2>", unsafe_allow_html=True)
    
    approvals = db.get_pending_approvals()
    
    if not approvals:
        # 使用 mock 数据
        mock_approvals = [
            {
                'priority': 'P0',
                'source_agent': '广告分析师',
                'action': '降低高 ACoS 关键词出价',
                'target_object': '关键词: ice ball maker',
                'risk_level': '高',
                'reasoning': 'ACoS 58%，远超盈亏平衡线 25%'
            },
            {
                'priority': 'P1',
                'source_agent': '利润风控员',
                'action': '暂停亏损 SKU 广告组',
                'target_object': 'SKU: B08XXX1234',
                'risk_level': '中',
                'reasoning': '连续 7 天负毛利，日均亏损 $45'
            },
            {
                'priority': 'P1',
                'source_agent': '选品决策官',
                'action': '进入小批量测试',
                'target_object': '产品: Ice Ball Mold',
                'risk_level': '中',
                'reasoning': '总分 76，结论 Test，建议测试 200 件'
            },
            {
                'priority': 'P2',
                'source_agent': '运营总参谋',
                'action': '安排竞品深度调研',
                'target_object': '竞品: 3 个 ASIN',
                'risk_level': '低',
                'reasoning': '差异化机会清晰，需验证竞品痛点'
            }
        ]
        approvals = mock_approvals
    
    if not approvals:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-icon">✅</div>
            <div class="empty-title">暂无待审批动作</div>
            <div class="empty-desc">所有 AI 员工建议已处理完毕</div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    # 渲染表格
    st.markdown("""
    <table class="saas-table">
        <thead>
            <tr>
                <th style="width: 60px;">优先级</th>
                <th style="width: 100px;">来源</th>
                <th>建议动作</th>
                <th>对象</th>
                <th style="width: 80px;">风险</th>
                <th>判断依据</th>
                <th style="width: 120px;">操作</th>
            </tr>
        </thead>
        <tbody>
    """, unsafe_allow_html=True)
    
    for approval in approvals:
        priority = approval.get('priority', 'P2')
        priority_color = {'P0': '#dc2626', 'P1': '#d97706', 'P2': '#6b7280'}.get(priority, '#6b7280')
        
        st.markdown(f"""
        <tr>
            <td><span style="color: {priority_color}; font-weight: 600;">{priority}</span></td>
            <td>{approval.get('source_agent', '')}</td>
            <td>{approval.get('action', '')}</td>
            <td>{approval.get('target_object', '')}</td>
            <td>{approval.get('risk_level', '')}</td>
            <td>{approval.get('reasoning', '')}</td>
            <td>
                <button class="btn-sm" style="padding: 4px 10px; font-size: 12px; margin-right: 4px;">同意</button>
                <button class="btn-sm" style="padding: 4px 10px; font-size: 12px;">拒绝</button>
            </td>
        </tr>
        """, unsafe_allow_html=True)
    
    st.markdown("</tbody></table>", unsafe_allow_html=True)


def render_task_logs(db):
    """渲染最新任务日志"""
    st.markdown("<h2>📝 最新任务日志</h2>", unsafe_allow_html=True)
    
    logs = db.get_task_logs(limit=10)
    
    if not logs:
        # Mock 数据
        mock_logs = [
            {'timestamp': '09:15', 'agent_id': '运营总参谋', 'task': '生成老板简报', 'description': '汇总今日所有 Agent 分析结果'},
            {'timestamp': '09:12', 'agent_id': '选品决策官', 'task': '完成选品评估', 'description': 'Ice Ball Mold 评分 76，结论 Test'},
            {'timestamp': '09:08', 'agent_id': '利润风控员', 'task': '发现毛利风险', 'description': '2 个 SKU 超出安全 ACoS 线'},
            {'timestamp': '09:05', 'agent_id': '广告分析师', 'task': '发现异常搜索词', 'description': '12 个搜索词 CTR < 0.3%'},
            {'timestamp': '09:03', 'agent_id': '广告分析师', 'task': '完成 CTR/CVR 计算', 'description': '全店平均 CTR 0.45%，CVR 12.3%'},
            {'timestamp': '09:01', 'agent_id': '广告分析师', 'task': '完成字段识别', 'description': '识别 23 个有效广告字段'},
            {'timestamp': '09:00', 'agent_id': '广告分析师', 'task': '开始读取广告报表', 'description': '加载 campaigns_report_20260508.csv'},
        ]
        logs = mock_logs
    
    if not logs:
        st.markdown("""
        <div class="empty-state">
            <div class="empty-icon">📝</div>
            <div class="empty-title">暂无任务日志</div>
            <div class="empty-desc">点击「开始今日巡检」生成日志</div>
        </div>
        """, unsafe_allow_html=True)
        return
    
    st.markdown('<div class="timeline">', unsafe_allow_html=True)
    
    for i, log in enumerate(logs):
        is_active = i == 0
        timestamp = log.get('timestamp', '')
        if isinstance(timestamp, str) and len(timestamp) > 5:
            timestamp = timestamp[-5:]
        
        agent = log.get('agent_id', '')
        task = log.get('task', '')
        desc = log.get('description', '')
        
        active_class = 'active' if is_active else ''
        
        st.markdown(f"""
        <div class="timeline-item {active_class}">
            <div class="timeline-time">{timestamp} · {agent}</div>
            <div class="timeline-text">{task}</div>
            <div style="font-size: 12px; color: #8e8e93; margin-top: 2px;">{desc}</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)


def init_mock_agents(db):
    """初始化 mock Agent 数据"""
    mock_agents = [
        {
            'agent_id': 'ads_agent',
            'agent_name': '广告分析师',
            'role': '广告数据巡检与优化建议',
            'status': '已完成',
            'current_task': '发现 12 个异常搜索词',
            'progress': 100,
            'findings': ['12 个搜索词 CTR < 0.3%', '3 个关键词 ACoS 超标', '建议降低 ice ball maker 出价']
        },
        {
            'agent_id': 'profit_agent',
            'agent_name': '利润风控员',
            'role': '利润监控与风险预警',
            'status': '已完成',
            'current_task': '发现 2 个 SKU 毛利风险',
            'progress': 100,
            'findings': ['SKU B08XXX1234 连续 7 天负毛利', 'SKU B08XXX5678 ACoS 超出安全线 15%']
        },
        {
            'agent_id': 'competitor_agent',
            'agent_name': '竞品情报员',
            'role': '竞品监控与策略分析',
            'status': '等待数据',
            'current_task': '等待竞品数据上传',
            'progress': 0,
            'findings': []
        },
        {
            'agent_id': 'listing_agent',
            'agent_name': 'Listing 策略师',
            'role': 'Listing 优化与关键词策略',
            'status': '空闲',
            'current_task': '等待任务分配',
            'progress': 0,
            'findings': []
        },
        {
            'agent_id': 'review_agent',
            'agent_name': '评论洞察员',
            'role': '评论分析与用户反馈挖掘',
            'status': '开发中',
            'current_task': '模块开发中',
            'progress': 30,
            'findings': []
        },
        {
            'agent_id': 'product_selection',
            'agent_name': '选品决策官',
            'role': '新品机会评估与进入策略判断',
            'status': '已完成',
            'current_task': '发现 1 个 Test 产品机会',
            'progress': 100,
            'findings': ['Ice Ball Mold 总分 76，结论 Test', '建议小批量测试 200 件', '差异化切入点：Easy Release 结构']
        },
        {
            'agent_id': 'director_agent',
            'agent_name': '运营总参谋',
            'role': '运营策略统筹与老板简报生成',
            'status': '需要确认',
            'current_task': '生成 5 条老板动作建议',
            'progress': 90,
            'findings': ['3 个高优先级动作待审批', '1 个选品机会待确认', '建议今日内处理广告优化']
        }
    ]
    
    for agent in mock_agents:
        db.update_agent_status(
            agent_id=agent['agent_id'],
            agent_name=agent['agent_name'],
            role=agent['role'],
            status=agent['status'],
            current_task=agent['current_task'],
            progress=agent['progress'],
            findings=agent['findings']
        )


def run_daily_inspection(db):
    """运行今日巡检"""
    st.toast("🚀 开始今日巡检...", icon="▶️")
    
    # 模拟巡检流程
    import time
    
    # 1. 广告分析师
    db.update_agent_status(
        agent_id='ads_agent',
        status='运行中',
        current_task='读取广告报表并分析',
        progress=50
    )
    db.add_task_log(agent_id='ads_agent', task='开始读取广告报表', description='加载 campaigns_report_20260508.csv')
    
    # 2. 利润风控员
    db.update_agent_status(
        agent_id='profit_agent',
        status='运行中',
        current_task='分析利润数据',
        progress=50
    )
    db.add_task_log(agent_id='profit_agent', task='开始利润分析', description='检查所有 SKU 毛利状况')
    
    # 3. 选品决策官
    db.update_agent_status(
        agent_id='product_selection',
        status='运行中',
        current_task='评估产品机会',
        progress=50
    )
    db.add_task_log(agent_id='product_selection', task='开始选品评估', description='分析 Ice Ball Mold 市场数据')
    
    # 4. 运营总参谋
    db.update_agent_status(
        agent_id='director_agent',
        status='运行中',
        current_task='汇总所有 Agent 结果',
        progress=50
    )
    db.add_task_log(agent_id='director_agent', task='开始生成简报', description='汇总广告、利润、选品分析结果')
    
    st.success("✅ 今日巡检完成！")
    st.rerun()
