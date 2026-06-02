"""
广告分析师 Agent 页面
上传广告报表，执行分析，查看建议
"""

import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime

from ..agents.ads_agent import AdsAgent
from ..agents.ads_ai_agent import run_ads_ai_diagnosis
from ..services.database import get_database
from ..services.report_generator import get_report_generator
from ..services.llm_client import load_ai_settings
from ..components.agent_card import render_agent_card, render_agent_status_badge
from ..components.task_log import render_step_indicator
from ..components.action_table import render_recommendations_table, render_action_summary
from ..utils.constants import DefaultConfig


def _render_keyword_placement_diagnosis(diagnosis: dict):
    """渲染关键词战略和广告位诊断。"""
    data_quality = diagnosis.get("data_quality", {})
    warnings = data_quality.get("warnings", [])
    for warning in warnings:
        st.warning(warning)

    strategy = diagnosis.get("keyword_strategy", {})
    strategy_labels = {
        "core_keywords": "核心战略词",
        "ranking_keywords": "排名投入词",
        "profit_keywords": "利润词",
        "long_tail_conversion_keywords": "长尾转化词",
        "exploration_keywords": "探索词",
        "waste_candidates": "疑似烧钱词",
    }
    cols = st.columns(3)
    for idx, (key, label) in enumerate(strategy_labels.items()):
        items = strategy.get(key, [])
        with cols[idx % 3]:
            preview = "、".join(items[:3]) if items else "暂无"
            st.metric(label, len(items), help=preview)

    placement_summary = diagnosis.get("placement_summary", {})
    if placement_summary:
        st.markdown("#### 广告位效率")
        rows = []
        placement_names = {
            "top_of_search": "Top of Search",
            "rest_of_search": "Rest of Search",
            "product_pages": "Product Pages",
            "unknown": "未知广告位",
        }
        for key, metrics in placement_summary.items():
            rows.append({
                "广告位": placement_names.get(key, key),
                "花费": metrics.get("spend", 0),
                "销售额": metrics.get("sales", 0),
                "订单": metrics.get("orders", 0),
                "ACoS": metrics.get("acos", 0),
                "CVR": metrics.get("cvr", 0),
                "ROAS": metrics.get("roas", 0),
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    actions = diagnosis.get("placement_actions", [])
    if actions:
        st.markdown("#### 广告位动作建议")
        action_rows = []
        for action in actions[:10]:
            action_rows.append({
                "优先级": action.get("priority", ""),
                "关键词": action.get("keyword", ""),
                "广告位": action.get("placement", ""),
                "建议": action.get("recommendation", ""),
                "原因": action.get("reason", ""),
                "需审批": "是" if action.get("requires_approval") else "否",
            })
        st.dataframe(pd.DataFrame(action_rows), use_container_width=True, hide_index=True)

    matrix = diagnosis.get("keyword_placement_matrix", [])
    if matrix:
        with st.expander("查看关键词 × 广告位矩阵"):
            matrix_rows = []
            for item in matrix[:20]:
                totals = item.get("totals", {})
                matrix_rows.append({
                    "关键词": item.get("keyword", ""),
                    "身份": item.get("strategy_type", ""),
                    "花费": totals.get("spend", 0),
                    "销售额": totals.get("sales", 0),
                    "订单": totals.get("orders", 0),
                    "ACoS": totals.get("acos", 0),
                    "诊断": item.get("diagnosis", ""),
                })
            st.dataframe(pd.DataFrame(matrix_rows), use_container_width=True, hide_index=True)


def render_ads_agent_page():
    """渲染广告分析师页面"""
    
    # 初始化 session state
    if 'ads_data' not in st.session_state:
        st.session_state.ads_data = None
    if 'ads_results' not in st.session_state:
        st.session_state.ads_results = None
    if 'ads_summary' not in st.session_state:
        st.session_state.ads_summary = None
    if 'ads_ai_diagnosis' not in st.session_state:
        st.session_state.ads_ai_diagnosis = None
    if 'ads_ai_context' not in st.session_state:
        st.session_state.ads_ai_context = None
    if 'ads_ai_context_path' not in st.session_state:
        st.session_state.ads_ai_context_path = None
    if 'ads_keyword_placement_diagnosis' not in st.session_state:
        st.session_state.ads_keyword_placement_diagnosis = None
    
    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #1f77b4;">📊 广告分析师 Agent</h2>
        <p style="color: #6c757d;">上传 Amazon 广告报表，AI 自动分析并生成优化建议</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 初始化 Agent
    ads_agent = AdsAgent()
    db = get_database()
    
    # ==================== Agent 状态 ====================
    agent_status = ads_agent.get_status()
    col1, col2 = st.columns([3, 1])
    
    with col1:
        render_agent_card(agent_status, expanded=True)
    with col2:
        # 手动刷新按钮
        if st.button("🔄 刷新状态"):
            st.rerun()
        
        # 重置按钮
        if st.button("🔴 重置 Agent"):
            ads_agent.reset()
            st.session_state.ads_data = None
            st.session_state.ads_results = None
            st.session_state.ads_summary = None
            st.rerun()
    
    st.markdown("---")
    
    # ==================== 文件上传 ====================
    st.markdown("### 📤 上传广告报表")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        uploaded_files = st.file_uploader(
            "支持 CSV 或 XLSX 格式，可多选",
            type=['csv', 'xlsx', 'xls'],
            accept_multiple_files=True,
            help="支持以下报表类型：\n- Sponsored Products Search Term Report\n- Sponsored Products Campaign Report\n- Sponsored Products Targeting Report"
        )
    
    with col2:
        # 配置选项
        target_acos = st.number_input(
            "目标 ACoS (%)",
            value=DefaultConfig.DEFAULT_TARGET_ACOS,
            min_value=0.0,
            max_value=100.0,
            step=1.0,
            help="用于判断 ACoS 是否超标"
        )
    
    # ==================== 执行分析 ====================
    if uploaded_files and st.button("🚀 开始分析", type="primary", use_container_width=True):
        
        # 合并所有上传的文件
        all_data = []
        
        for uploaded_file in uploaded_files:
            try:
                if uploaded_file.name.endswith('.csv'):
                    df = pd.read_csv(uploaded_file)
                else:
                    df = pd.read_excel(uploaded_file)
                
                df['source_file'] = uploaded_file.name
                all_data.append(df)
                
                st.success(f"✅ 已加载: {uploaded_file.name} ({len(df)} 行)")
            except Exception as e:
                st.error(f"❌ 加载 {uploaded_file.name} 失败: {str(e)}")
        
        if all_data:
            # 合并数据
            combined_df = pd.concat(all_data, ignore_index=True)
            st.session_state.ads_data = combined_df
            
            # 显示数据预览
            with st.expander("📋 数据预览"):
                st.dataframe(combined_df.head(10), use_container_width=True)
                st.caption(f"共 {len(combined_df)} 行数据")
            
            # 执行分析（带步骤动画）
            progress_bar = st.progress(0, "准备分析...")
            steps_placeholder = st.empty()
            
            def on_progress(step_name, step_idx, total, detail=""):
                pct = step_idx / total
                progress_bar.progress(pct, f"步骤 {step_idx}/{total}: {step_name}")
                detail_html = f' — <span style="color:#0071e3;">{detail}</span>' if detail else ''
                steps_placeholder.markdown(
                    f"<div style='color:#86868b;font-size:0.9em;padding:4px 0;'>"
                    f"<span style='color:#34c759;'>✓</span> {step_name}{detail_html}"
                    f"</div>",
                    unsafe_allow_html=True
                )
            
            with st.status("🤖 广告分析师工作中...", expanded=True) as status:
                results = ads_agent.run(
                    data=combined_df, 
                    target_acos=target_acos,
                    progress_callback=on_progress
                )
            
            progress_bar.progress(1.0 if results.get('success') else 0, 
                                  "分析完成!" if results.get('success') else "分析失败")
            
            if results.get('success'):
                st.session_state.ads_results = results.get('recommendations', [])
                st.session_state.ads_summary = results.get('summary', {})
                
                st.success("✅ 分析完成！")
                
                # 显示发现
                findings = results.get('findings', [])
                if findings:
                    st.markdown("### 📋 分析发现")
                    for finding in findings:
                        st.markdown(f"- {finding}")
            else:
                st.error(f"❌ 分析失败: {results.get('error', '未知错误')}")
    
    # ==================== 分析结果 ====================
    if st.session_state.ads_results:
        st.markdown("---")
        st.markdown("### 📊 分析结果")
        
        # 汇总统计
        summary = st.session_state.ads_summary
        if summary:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("总 Campaign", summary.get('total_campaigns', 0))
            with col2:
                st.metric("总花费", f"${summary.get('total_spend', 0):,.2f}")
            with col3:
                st.metric("整体 ACoS", f"{summary.get('overall_acos', 0):.1f}%")
            with col4:
                st.metric("整体 ROAS", f"{summary.get('overall_roas', 0):.2f}x")
        
        # 动作汇总
        recommendations = st.session_state.ads_results
        st.markdown("#### 动作汇总")
        render_action_summary(recommendations)
        
        # 建议表格
        st.markdown("#### 详细建议")
        render_recommendations_table(recommendations)

        # ==================== 关键词与广告位诊断 ====================
        st.markdown("---")
        st.markdown("### 🎯 关键词与广告位诊断")
        st.caption("单独识别关键词战略身份，并拆解 Top of Search / Rest of Search / Product Pages 的效率。")

        from ..services.keyword_placement_analyzer import build_keyword_placement_diagnosis

        kp_bc = {
            "target_acos": st.session_state.get('config_target_acos', target_acos),
            "strategic_keywords": st.session_state.get('config_strategic_keywords', ''),
        }
        kp_diagnosis = build_keyword_placement_diagnosis(
            st.session_state.ads_data,
            business_context=kp_bc,
        )
        st.session_state.ads_keyword_placement_diagnosis = kp_diagnosis
        _render_keyword_placement_diagnosis(kp_diagnosis)
        
        # ==================== 生成 AI 诊断上下文 ====================
        st.markdown("---")
        st.markdown("### 📋 生成 AI 诊断上下文")
        st.caption("基于当前规则分析结果，生成供大模型使用的精简 JSON 文件。不包含完整原始数据。")
        
        from ..services.ads_ai_context_builder import build_ads_ai_context, save_context, generate_context_filename
        
        bc = {
            "target_acos": st.session_state.get('config_target_acos', DefaultConfig.DEFAULT_TARGET_ACOS),
            "goal": st.session_state.get('config_ad_goal', 'balance_profit_and_ranking'),
            "strategic_keywords": st.session_state.get('config_strategic_keywords', ''),
            "marketplace": "Amazon US",
        }
        # 将战略关键词字符串转为列表
        if isinstance(bc["strategic_keywords"], str):
            bc["strategic_keywords"] = [k.strip() for k in bc["strategic_keywords"].split("\n") if k.strip()]
        
        # 收集已加载的文件信息
        loaded_files = []
        row_counts = {}
        data = st.session_state.ads_data
        if data is not None and 'source_file' in data.columns:
            for fname in data['source_file'].unique():
                loaded_files.append(fname)
                row_counts[fname] = int((data['source_file'] == fname).sum())
        
        gen_col1, gen_col2 = st.columns([1, 1])
        
        with gen_col1:
            if st.button("⚡ 生成 AI 诊断上下文", type="primary", use_container_width=True):
                try:
                    # 构建上下文
                    context = build_ads_ai_context(
                        ads_summary=st.session_state.ads_summary or {},
                        recommendations=st.session_state.ads_results or [],
                        ads_data=st.session_state.ads_data,
                        loaded_files=loaded_files,
                        row_counts=row_counts,
                        expected_reports=None,
                        field_warnings=None,
                        business_context=bc,
                    )
                    
                    # 保存到文件
                    filepath = save_context(context)
                    
                    # 存入 session state 供预览和下载
                    st.session_state.ads_ai_context = context
                    st.session_state.ads_ai_context_path = filepath
                    
                    # 记录日志
                    db.add_task_log(
                        agent_id='ads_agent',
                        task='生成 AI 诊断上下文',
                        step='ai_context',
                        status='completed',
                        description=f'保存至 {os.path.basename(filepath)}'
                    )
                    
                    st.success(f"✅ AI 诊断上下文已生成：`{os.path.basename(filepath)}`")
                    st.rerun()
                
                except Exception as e:
                    st.error(f"❌ 生成失败: {str(e)}")
        
        with gen_col2:
            if st.session_state.get('ads_ai_context'):
                ctx = st.session_state.ads_ai_context
                json_str = json.dumps(ctx, indent=2, ensure_ascii=False)
                
                # 预览按钮
                with st.expander("🔍 预览 AI 上下文"):
                    st.json(ctx)
                
                # 下载按钮
                fname = os.path.basename(st.session_state.ads_ai_context_path) if st.session_state.get('ads_ai_context_path') else "ads_ai_context.json"
                st.download_button(
                    label="⬇️ 下载 JSON 文件",
                    data=json_str,
                    file_name=fname,
                    mime="application/json",
                    use_container_width=True,
                )
        
        # ==================== AI 深度诊断 ====================
        st.markdown("---")
        st.markdown("### 🤖 AI 深度诊断")
        
        ai_settings = load_ai_settings()
        has_context = st.session_state.get('ads_ai_context') is not None
        has_api_key = bool(ai_settings.get('api_key', ''))
        ai_enabled = ai_settings.get('enable_ai_diagnosis', False)
        
        if not has_api_key or not ai_enabled:
            st.info("💡 **尚未配置 AI 模型 API Key。** 请在系统设置中配置，或继续使用规则诊断。")
        elif not has_context:
            st.info("💡 **请先完成规则分析并生成 AI 诊断上下文。**")
        else:
            if st.button("🧠 启动 AI 深度诊断", type="primary", use_container_width=True):
                st.session_state._run_ai_diagnosis = True
                st.rerun()
        
        # ---- 执行 AI 诊断 ----
        if st.session_state.get('_run_ai_diagnosis'):
            st.session_state._run_ai_diagnosis = False
            
            progress_bar = st.progress(0, "AI 准备中...")
            steps_placeholder = st.empty()
            
            def ai_on_progress(step_name, step_idx, total, detail=""):
                pct = step_idx / total
                progress_bar.progress(pct, f"AI: {step_name}")
                detail_html = f' — <span style="color:#0071e3;">{detail}</span>' if detail else ''
                steps_placeholder.markdown(
                    f"<div style='color:#86868b;font-size:0.9em;padding:4px 0;'>"
                    f"<span style='color:#34c759;'>✓</span> {step_name}{detail_html}"
                    f"</div>",
                    unsafe_allow_html=True
                )
            
            with st.status("🤖 AI 深度诊断中...", expanded=True):
                ai_result = run_ads_ai_diagnosis(
                    ads_ai_context=st.session_state.ads_ai_context,
                    ai_settings=ai_settings,
                    progress_callback=ai_on_progress,
                )
            
            progress_bar.progress(1.0 if ai_result.get('success') else 0,
                                "AI 诊断完成" if ai_result.get('success') else "AI 诊断失败")
            
            if ai_result.get('success'):
                st.session_state.ads_ai_diagnosis = ai_result.get('ai_diagnosis')
                mode = ai_result.get('mode', 'template')
                st.success(f"✅ AI 深度诊断完成（{'真实 AI 分析' if mode == 'ai' else '模板规则诊断'}）")
                
                approval_count = ai_result.get('pending_approvals', 0)
                if approval_count > 0:
                    st.info(f"📋 {approval_count} 条建议已写入审批中心")
                
                saved_path = ai_result.get('saved_path')
                if saved_path:
                    st.caption(f"结果已保存: {os.path.basename(saved_path)}")
            else:
                error_msg = ai_result.get('error', '未知错误')
                if 'JSON' in error_msg:
                    st.error("❌ AI 返回内容不是合法 JSON，请检查模型输出或降低 temperature。")
                    with st.expander("🔍 原始返回"):
                        st.code(ai_result.get('raw_response', error_msg))
                else:
                    st.error(f"❌ AI 诊断失败: {error_msg}")
        
        # ---- AI 诊断结果展示 ----
        if st.session_state.ads_ai_diagnosis:
            diagnosis = st.session_state.ads_ai_diagnosis
            template_mode = diagnosis.get('_template_mode', False)
            
            st.markdown("---")
            
            if template_mode:
                st.info("⚠️ 以下为模板规则诊断结果（非 AI 分析）。配置 API Key 并启用后可获得 AI 深度分析。")
            
            st.markdown("#### 🤖 AI 深度诊断结果")
            
            # 1. 总体判断
            oj = diagnosis.get('overall_judgement', {})
            score = oj.get('health_score', 0)
            status_text = oj.get('status', '未知')
            main_issue = oj.get('main_issue', '')
            score_color = "#34c759" if score >= 70 else "#ff9f0a" if score >= 40 else "#ff3b30"
            
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                st.markdown(f"""<div style="text-align:center;padding:16px;background:#fff;border-radius:12px;border:1px solid #e5e5ea;box-shadow:0 1px 3px rgba(0,0,0,0.05);"><div style="font-size:2.5em;font-weight:700;color:{score_color};">{score}</div><div style="color:#86868b;font-size:0.8em;">健康分</div></div>""", unsafe_allow_html=True)
            with col2:
                st.markdown(f"""<div style="text-align:center;padding:16px;background:#fff;border-radius:12px;border:1px solid #e5e5ea;box-shadow:0 1px 3px rgba(0,0,0,0.05);"><div style="font-size:1.2em;font-weight:600;color:#1d1d1f;">{status_text}</div><div style="color:#86868b;font-size:0.8em;">账户状态</div></div>""", unsafe_allow_html=True)
            with col3:
                summary_text = diagnosis.get('summary', '')
                st.markdown(f"""<div style="padding:14px;background:#fff;border-radius:12px;border:1px solid #e5e5ea;box-shadow:0 1px 3px rgba(0,0,0,0.05);min-height:72px;"><div style="color:#1d1d1f;font-size:0.9em;">{main_issue}</div><div style="color:#86868b;font-size:0.8em;margin-top:4px;">{summary_text}</div></div>""", unsafe_allow_html=True)
            
            # 2. 关键发现
            key_findings = diagnosis.get('key_findings', [])
            if key_findings:
                st.markdown("#### 🔍 关键发现")
                for kf in key_findings:
                    with st.expander(kf.get('title', '发现')):
                        st.markdown(f"**详情**: {kf.get('detail', '')}")
                        st.caption(f"**数据依据**: {kf.get('evidence', '')}")
            
            # 3. 建议动作表
            actions = diagnosis.get('actions', [])
            if actions:
                st.markdown("#### 📋 建议动作")
                action_data = []
                for a in actions:
                    action_data.append({
                        '优先级': a.get('priority', ''),
                        '对象': a.get('object_name', ''),
                        '关键词身份': a.get('keyword_strategy_type', ''),
                        '广告位': a.get('placement', ''),
                        '问题': a.get('issue', ''),
                        '建议': a.get('recommendation', ''),
                        '风险': a.get('risk_level', ''),
                        '需审批': '✅' if a.get('requires_approval') else '❌',
                    })
                st.dataframe(pd.DataFrame(action_data), use_container_width=True, hide_index=True)
            
            # 4. 不触碰 & 观察清单
            col_left, col_right = st.columns(2)
            with col_left:
                do_not = diagnosis.get('do_not_touch', [])
                if do_not:
                    st.markdown("#### 🛡️ 不建议触碰")
                    for item in do_not:
                        st.markdown(f"- **{item.get('object_name', '')}**: {item.get('reason', '')}")
            with col_right:
                watch = diagnosis.get('watchlist', [])
                if watch:
                    st.markdown("#### 👀 观察清单")
                    for item in watch:
                        st.markdown(f"- **{item.get('object_name', '')}**: {item.get('reason', '')}")
                        st.caption(f"  下次检查: {item.get('next_check', '')}")
            
            # 5. 老板简报
            boss_brief = diagnosis.get('boss_brief', '')
            if boss_brief:
                st.markdown("#### 📄 老板简报")
                st.markdown(f"""<div style="padding:14px;background:linear-gradient(135deg,#f5f5f7,#e8e8ed);border-radius:12px;border-left:4px solid #0071e3;"><p style="color:#1d1d1f;font-size:0.95em;line-height:1.6;margin:0;">{boss_brief}</p></div>""", unsafe_allow_html=True)
            
            # 6. 原始 JSON
            with st.expander("🔍 查看原始 JSON"):
                st.json(diagnosis)
        
        # ==================== 导出报告 ====================
        st.markdown("---")
        st.markdown("### 📥 导出报告")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("📊 导出 Excel 报告", use_container_width=True):
                try:
                    report_gen = get_report_generator()
                    data = st.session_state.ads_data
                    results = st.session_state.ads_results
                    
                    file_path, file_name = report_gen.generate_ads_report(
                        data=data,
                        recommendations=results,
                        summary=summary
                    )
                    
                    st.success(f"✅ 报告已保存: {file_name}")
                    
                    # 提供下载链接
                    with open(file_path, 'rb') as f:
                        st.download_button(
                            label="⬇️ 下载 Excel 文件",
                            data=f,
                            file_name=file_name,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                        )
                except Exception as e:
                    st.error(f"❌ 导出失败: {str(e)}")
        
        with col2:
            # 导出原始数据
            if st.button("📋 导出原始数据 (CSV)", use_container_width=True):
                try:
                    data = st.session_state.ads_data
                    if data is not None:
                        csv = data.to_csv(index=False).encode('utf-8-sig')
                        st.download_button(
                            label="⬇️ 下载 CSV",
                            data=csv,
                            file_name=f"ads_data_{datetime.now().strftime('%Y%m%d')}.csv",
                            mime="text/csv"
                        )
                except Exception as e:
                    st.error(f"❌ 导出失败: {str(e)}")
    
    # ==================== 历史日志 ====================
    st.markdown("---")
    st.markdown("### 📝 执行日志")
    
    logs = db.get_task_logs(agent_id='ads_agent', limit=20)
    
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
                'needs_confirmation': '⚠️',
                'loaded': '📥'
            }
            icon = status_icons.get(status, '📌')
            
            st.markdown(f"{icon} **{timestamp}** - {task}" + (f": {description}" if description else ""))
    else:
        st.info("暂无执行日志")
