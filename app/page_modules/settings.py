"""
设置页面
配置系统参数和查看帮助
"""

import streamlit as st
import os

from ..utils.constants import DefaultConfig
from ..services.database import get_database
from ..services.report_generator import get_report_generator
from ..services.llm_client import get_llm_client


def render_settings_page():
    """渲染设置页面"""
    
    # 页面标题
    st.markdown("""
    <div style="padding: 10px 0;">
        <h2 style="color: #6c757d;">⚙️ 系统设置</h2>
        <p style="color: #6c757d;">配置系统参数和管理数据</p>
    </div>
    """, unsafe_allow_html=True)
    
    # ==================== 标签页 ====================
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📊 默认配置", "🤖 AI 配置", "📁 数据管理", "ℹ️ 关于系统", "🆘 帮助指南"
    ])
    
    with tab1:
        render_default_config()
    
    with tab2:
        render_ai_config()
    
    with tab3:
        render_data_management()
    
    with tab4:
        render_about_system()
    
    with tab5:
        render_help_guide()


def render_default_config():
    """渲染默认配置"""
    
    st.markdown("### 📊 默认配置参数")
    
    # 读取当前配置（从 session state 或默认值）
    if 'config_target_acos' not in st.session_state:
        st.session_state.config_target_acos = DefaultConfig.DEFAULT_TARGET_ACOS
    if 'config_safe_margin' not in st.session_state:
        st.session_state.config_safe_margin = DefaultConfig.DEFAULT_SAFE_MARGIN
    if 'config_min_clicks' not in st.session_state:
        st.session_state.config_min_clicks = DefaultConfig.MIN_CLICKS_FOR_ANALYSIS
    
    col1, col2 = st.columns(2)
    
    with col1:
        target_acos = st.number_input(
            "默认目标 ACoS (%)",
            value=st.session_state.config_target_acos,
            min_value=0.0,
            max_value=100.0,
            step=1.0,
            help="用于判断广告 ACoS 是否达标"
        )
        
        safe_margin = st.number_input(
            "默认安全毛利率 (%)",
            value=st.session_state.config_safe_margin,
            min_value=0.0,
            max_value=50.0,
            step=0.5,
            help="预留的安全利润空间"
        )
    
    with col2:
        min_clicks = st.number_input(
            "最小点击数阈值",
            value=st.session_state.config_min_clicks,
            min_value=1,
            max_value=100,
            step=1,
            help="低于此值的关键词将被标记为数据不足"
        )
        
        st.info("💡 配置保存在本次会话中，刷新页面后将重置")
    
    # 保存按钮
    if st.button("💾 保存配置", type="primary"):
        st.session_state.config_target_acos = target_acos
        st.session_state.config_safe_margin = safe_margin
        st.session_state.config_min_clicks = min_clicks
        st.success("✅ 配置已保存")
    
    # 显示当前配置
    st.markdown("---")
    st.markdown("#### 当前配置值")
    
    st.json({
        'target_acos': st.session_state.config_target_acos,
        'safe_margin': st.session_state.config_safe_margin,
        'min_clicks': st.session_state.config_min_clicks,
        'bid_decrease_large': DefaultConfig.BID_DECREASE_LARGE,
        'bid_decrease_medium': DefaultConfig.BID_DECREASE_MEDIUM,
        'bid_decrease_small': DefaultConfig.BID_DECREASE_SMALL,
        'bid_increase': DefaultConfig.BID_INCREASE
    })


def render_data_management():
    """渲染数据管理"""
    
    st.markdown("### 📁 数据管理")
    
    db = get_database()
    report_gen = get_report_generator()
    
    # ==================== 数据库统计 ====================
    st.markdown("#### 📊 数据库统计")
    
    stats = db.get_dashboard_stats()
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("今日任务数", stats.get('today_tasks', 0))
    with col2:
        st.metric("待审批数", stats.get('pending_approvals', 0))
    with col3:
        st.metric("今日报告数", stats.get('today_reports', 0))
    
    # ==================== 文件管理 ====================
    st.markdown("#### 📂 已生成报告")
    
    reports = report_gen.list_reports()
    
    if reports:
        # 按类型分组
        report_types = {}
        for report in reports:
            rtype = report.get('type', 'other')
            if rtype not in report_types:
                report_types[rtype] = []
            report_types[rtype].append(report)
        
        for rtype, type_reports in report_types.items():
            with st.expander(f"📁 {rtype} ({len(type_reports)} 个)"):
                for report in type_reports[:10]:  # 最多显示10个
                    col1, col2 = st.columns([4, 1])
                    with col1:
                        st.markdown(f"- {report['name']}")
                        st.caption(f"   大小: {report['size']/1024:.1f} KB | 修改: {report['modified']}")
                    with col2:
                        try:
                            with open(report['path'], 'rb') as f:
                                content = f.read()
                            st.download_button(
                                label="⬇️",
                                data=content,
                                file_name=report['name'],
                                key=f"dl_{report['path']}"
                            )
                        except:
                            pass
    else:
        st.info("暂无已生成的报告")
    
    # ==================== 清理数据 ====================
    st.markdown("---")
    st.markdown("#### 🗑️ 数据清理")
    
    st.warning("⚠️ 清理操作不可恢复，请谨慎使用")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🗑️ 清理任务日志", use_container_width=True):
            st.info("功能开发中...")
    
    with col2:
        if st.button("🗑️ 清理历史报告", use_container_width=True):
            st.info("功能开发中...")


def render_about_system():
    """渲染关于系统"""
    
    st.markdown("### ℹ️ 关于 Amazon AI Agent 运营工作台")
    
    st.markdown("""
    #### 系统信息
    
    | 项目 | 内容 |
    |------|------|
    | 系统名称 | Amazon AI Agent Team |
    | 版本 | v0.2 |
    | 开发日期 | 2026-05-08 |
    | 技术栈 | Python + Streamlit + Pandas + SQLite |
    """)
    
    st.markdown("""
    #### 功能特性
    
    - ✅ 支持上传 Amazon 广告报表（CSV/XLSX）
    - ✅ 支持上传 SKU 成本表
    - ✅ 自动计算广告指标（CTR/CVR/ACoS/ROAS）
    - ✅ P0/P1/P2 规则自动判断
    - ✅ 利润风险评估
    - ✅ 审批中心管理
    - ✅ 老板简报自动生成
    - ✅ Excel/Markdown 报告导出
    
    #### 技术架构
    
    - **前端**: Streamlit Web 界面
    - **数据处理**: Pandas 数据分析
    - **持久化**: SQLite 本地数据库
    - **AI 接口**: OpenAI API（预留）
    """)
    
    st.markdown("""
    #### 开发者信息
    
    本系统由 AI 辅助开发，采用模块化设计，方便后续扩展和维护。
    
    **核心模块**:
    - `agents/`: AI Agent 实现
    - `services/`: 业务服务层
    - `components/`: UI 组件
    - `utils/`: 工具函数
    """)


def render_help_guide():
    """渲染帮助指南"""
    
    st.markdown("### 🆘 使用帮助")
    
    with st.expander("📖 如何上传广告报表？"):
        st.markdown("""
        1. 进入「广告分析师」页面
        2. 点击文件上传区域
        3. 选择 CSV 或 XLSX 格式的报表
        4. 支持多选，可同时上传多个文件
        5. 点击「开始分析」按钮
        
        **支持的报表类型**:
        - Sponsored Products Search Term Report
        - Sponsored Products Campaign Report
        - Sponsored Products Targeting Report
        """)
    
    with st.expander("📖 如何使用 SKU 成本表？"):
        st.markdown("""
        1. 进入「利润风控员」页面
        2. 上传包含以下字段的成本表:
           - SKU
           - 售价 (Selling Price)
           - 产品成本 (Product Cost)
           - FBA 费用
           - 推荐费
           - 头程运费
           - 其他费用
        3. 可选：同时上传广告数据用于交叉分析
        4. 点击「开始分析」按钮
        """)
    
    with st.expander("📖 如何理解 ACoS？"):
        st.markdown("""
        **ACoS = 广告成本销售比**
        
        公式: `ACoS = 广告花费 / 销售额 × 100%`
        
        **示例**:
        - 花费 $10，获得销售额 $50 → ACoS = 20%
        - 花费 $30，获得销售额 $50 → ACoS = 60%
        
        **如何判断**:
        - ACoS < 目标值: ✅ 健康
        - ACoS ≈ 目标值: 🟡 观察
        - ACoS > 目标值×1.5: 🔴 危险
        """)
    
    with st.expander("📖 P0/P1/P2 优先级含义？"):
        st.markdown("""
        - **P0 (🔴 立即处理)**: 严重问题，需要立即处理
          - 高花费零转化
          - ACoS 严重超标
        
        - **P1 (🟡 尽快处理)**: 中等问题，建议尽快处理
          - ACoS 偏高
          - 转化效率低
        
        - **P2 (🟢 观察)**: 轻微问题或数据不足
          - 继续观察
          - 趋势改善中
        """)
    
    with st.expander("📖 如何导出报告？"):
        st.markdown("""
        **导出位置**:
        - Markdown 简报: `outputs/daily_reports/`
        - Excel 报告: `outputs/ads_reports/`
        - 综合报告: `outputs/exported_excels/`
        
        **导出方式**:
        1. 页面内下载按钮（直接下载）
        2. 文件管理器查看 outputs 目录
        
        **文件名格式**:
        - 简报: `daily_report_YYYYMMDD.md`
        - 广告报告: `ads_report_YYYYMMDD.xlsx`
        - 利润报告: `profit_report_YYYYMMDD.xlsx`
        """)
    
    with st.expander("📖 如何解决常见问题？"):
        st.markdown("""
        **问题: 报表上传失败**
        - 检查文件格式是否为 CSV 或 XLSX
        - 检查文件是否损坏
        - 尝试另存为 UTF-8 编码的 CSV
        
        **问题: 字段识别失败**
        - 确保报表包含必要字段：impressions, clicks, spend, sales
        - 检查字段名称是否与 Amazon 导出格式一致
        
        **问题: 指标计算为 0**
        - 检查原始数据是否有空值
        - 确保数值字段为数字格式
        
        **问题: Agent 状态异常**
        - 点击「重置 Agent」按钮
        - 刷新页面重新开始
        """)

# ==================== AI 配置 ====================

import json as _json
import os as _os
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError


def _test_api_connection(api_base: str, api_key: str, model: str, verify_ssl: bool = True) -> tuple:
    """测试 API 连接是否畅通

    Returns:
        (success: bool, message: str)
    """
    import ssl
    url = f"{api_base.rstrip('/')}/chat/completions"
    payload = _json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "test"}],
        "max_tokens": 5,
    }, ensure_ascii=False).encode("utf-8")

    ctx = ssl.create_default_context() if verify_ssl else ssl._create_unverified_context()

    try:
        req = Request(url, data=payload, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {api_key}")

        with urlopen(req, timeout=15, context=ctx) as resp:
            if resp.status == 200:
                return True, f"✅ 连接成功 — 模型 `{model}` 响应正常 (HTTP 200)"
            return False, f"⚠️ API 返回 HTTP {resp.status}"

    except HTTPError as e:
        try:
            err_body = e.read().decode("utf-8")[:300]
            err_json = _json.loads(err_body)
            err_msg = err_json.get("error", {}).get("message", err_body)
        except Exception:
            err_msg = str(e)
        return False, f"❌ API 错误 (HTTP {e.code}): {err_msg}"

    except URLError as e:
        return False, f"❌ 无法连接到 `{api_base}` — {str(e.reason)}"

    except Exception as e:
        return False, f"❌ 连接失败: {str(e)}"

_AI_CONFIG_PATH = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(
    _os.path.abspath(__file__)))), "config", "ai_settings.json")

_PROJECT_ROOT = _os.path.dirname(_os.path.dirname(_os.path.dirname(
    _os.path.abspath(__file__))))
_ENV_PATH = _os.path.join(_PROJECT_ROOT, ".env")


def _load_env_api_key() -> str:
    """从 .env 文件读取 API Key"""
    try:
        if _os.path.exists(_ENV_PATH):
            with open(_ENV_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("OPENAI_API_KEY="):
                        return line.split("=", 1)[1].strip().strip("\"'")
    except Exception:
        pass
    return ""


def _save_env_api_key(api_key: str):
    """保存 API Key 到 .env 文件"""
    lines = []
    found = False
    if _os.path.exists(_ENV_PATH):
        with open(_ENV_PATH, "r", encoding="utf-8") as f:
            lines = f.readlines()
    with open(_ENV_PATH, "w", encoding="utf-8") as f:
        for line in lines:
            if line.strip().startswith("OPENAI_API_KEY="):
                f.write(f"OPENAI_API_KEY={api_key}\n")
                found = True
            else:
                f.write(line)
        if not found:
            f.write(f"OPENAI_API_KEY={api_key}\n")


def _load_ai_config() -> dict:
    """加载 AI 配置，api_key 从 .env 读取"""
    cfg = {}
    try:
        if _os.path.exists(_AI_CONFIG_PATH):
            with open(_AI_CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = _json.load(f)
    except Exception:
        pass
    # api_key 从 .env 读取，配置文件中不再存储
    cfg["api_key"] = _load_env_api_key()
    return cfg


def _save_ai_config(cfg: dict):
    """保存 AI 配置，api_key 写 .env，其他写 config/ai_settings.json"""
    from dotenv import load_dotenv

    # 提取并保存 API Key 到 .env
    api_key = cfg.pop("api_key", "")
    if api_key:
        _save_env_api_key(api_key)

    # 其余配置写入 JSON
    _os.makedirs(_os.path.dirname(_AI_CONFIG_PATH), exist_ok=True)
    with open(_AI_CONFIG_PATH, "w", encoding="utf-8") as f:
        _json.dump(cfg, f, indent=2, ensure_ascii=False)

    # 恢复 cfg（调用方可能继续使用）
    cfg["api_key"] = api_key


def render_ai_config():
    """渲染 AI 模型配置"""
    st.markdown("### 🤖 AI 模型配置")
    st.markdown("配置 AI 深度诊断所需的模型参数（支持 OpenAI-compatible API）")

    # 从配置文件加载
    cfg = _load_ai_config()
    llm = get_llm_client()

    # 首次加载时同步到 session state
    if '_ai_config_loaded' not in st.session_state:
        st.session_state.config_ai_api_key = cfg.get("api_key", "")
        st.session_state.config_ai_api_base = cfg.get("api_base_url", "https://api.openai.com/v1")
        st.session_state.config_ai_model = cfg.get("model_name", "gpt-4o-mini")
        st.session_state.config_ad_goal = cfg.get("ad_goal", "balance_profit_and_ranking")
        st.session_state.config_strategic_keywords = cfg.get("strategic_keywords", "")
        st.session_state.config_ai_temperature = cfg.get("temperature", 0.2)
        st.session_state.config_ai_max_tokens = cfg.get("max_tokens", 4000)
        st.session_state.config_ai_enabled = cfg.get("enable_ai_diagnosis", False)
        st.session_state.config_ai_verify_ssl = cfg.get("verify_ssl", True)
        st.session_state._ai_config_loaded = True

    st.markdown("#### 🔑 API 配置")
    col1, col2 = st.columns(2)
    with col1:
        enable_ai = st.checkbox(
            "启用 AI 深度诊断",
            value=st.session_state.config_ai_enabled,
            help="关闭后不影响规则分析功能"
        )
        api_key = st.text_input(
            "API Key", value=st.session_state.config_ai_api_key,
            type="password", placeholder="sk-...", key="settings_api_key"
        )
        api_base = st.text_input(
            "API Base URL", value=st.session_state.config_ai_api_base,
            placeholder="https://api.openai.com/v1", key="settings_api_base"
        )
    with col2:
        model_options = ["gpt-4o-mini", "gpt-4o", "gpt-4-turbo", "gpt-3.5-turbo", "deepseek-chat", "qwen-plus", "custom"]
        current_model = st.session_state.config_ai_model
        try:
            idx = model_options.index(current_model)
        except ValueError:
            idx = model_options.index("custom")
        model = st.selectbox("模型名称", options=model_options, index=idx, key="settings_model")
        if model == "custom":
            model = st.text_input("自定义模型名", placeholder="your-model-name", key="settings_custom_model")

        temperature = st.slider(
            "Temperature", 0.0, 1.0, st.session_state.config_ai_temperature, 0.1,
            help="越低越严谨，越高越有创造性"
        )
        max_tokens = st.number_input(
            "Max Tokens", 500, 16000, st.session_state.config_ai_max_tokens, 500,
            help="单次响应的最大 token 数"
        )
        verify_ssl = st.checkbox(
            "验证 SSL 证书",
            value=st.session_state.config_ai_verify_ssl,
            help="部分私有部署或 DeepSeek 可能需要关闭"
        )

    st.markdown("#### 🎯 广告策略默认值")
    col1, col2 = st.columns(2)
    with col1:
        goal_map = {"balance_profit_and_ranking": 0, "control_profit": 1, "boost_ranking": 2}
        ad_goal = st.selectbox(
            "默认广告目标",
            options=[("balance_profit_and_ranking", "平衡利润与排名"),
                     ("control_profit", "控利润"),
                     ("boost_ranking", "打排名")],
            format_func=lambda x: x[1],
            index=goal_map.get(st.session_state.config_ad_goal, 0),
            key="settings_ad_goal"
        )
        ad_goal = ad_goal[0]
    with col2:
        strategic_kws = st.text_area(
            "战略关键词（每行一个）",
            value=st.session_state.config_strategic_keywords,
            height=120, placeholder="brand core keyword", key="settings_kws"
        )

    st.markdown("#### 📡 当前状态")
    if api_key:
        st.success(f"✅ API Key 已配置 — 模型: {model} | 端点: {api_base}")
    else:
        st.info("ℹ️ 尚未配置 API Key，AI 深度诊断将使用模板规则回退")

    # 测试连接按钮
    if api_key and api_base and model:
        if st.button("🔌 测试连接", use_container_width=False):
            with st.spinner("测试中..."):
                ok, msg = _test_api_connection(api_base, api_key, model, verify_ssl)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    if st.button("💾 保存 AI 配置", type="primary"):
        # 更新 session state
        st.session_state.config_ai_enabled = enable_ai
        st.session_state.config_ai_api_key = api_key
        st.session_state.config_ai_api_base = api_base
        st.session_state.config_ai_model = model
        st.session_state.config_ad_goal = ad_goal
        st.session_state.config_strategic_keywords = strategic_kws
        st.session_state.config_ai_temperature = temperature
        st.session_state.config_ai_max_tokens = max_tokens
        st.session_state.config_ai_verify_ssl = verify_ssl

        # 持久化到文件
        cfg = {
            "enable_ai_diagnosis": enable_ai,
            "api_base_url": api_base,
            "api_key": api_key,
            "model_name": model,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "verify_ssl": verify_ssl,
            "ad_goal": ad_goal,
            "strategic_keywords": strategic_kws,
            "target_acos": st.session_state.get("config_target_acos", 25),
        }
        _save_ai_config(cfg)

        # 更新 LLM 客户端
        llm.configure(
            api_key=api_key if api_key else None,
            api_base=api_base if api_base else None,
            model=model if model else None,
        )
        st.success("✅ AI 配置已保存（API Key 已存入 .env 文件）")
        st.rerun()
