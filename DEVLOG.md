# DEVLOG — Amazon AI Agent Team

> 换 AI 工具后，第一条指令：**「读 DEVLOG.md，了解项目最新状态」**

---

## 2026-06-02 · 项目状态快照

### 基本信息
- **版本**: v0.2
- **目标**: 本地运行的 Amazon 广告运营 AI 工作台
- **技术栈**: Streamlit + Pandas + SQLite + DeepSeek LLM
- **启动**: `streamlit run app/main.py` → http://localhost:8501

### 架构
```
app/
├── main.py                    # 主入口 + 页面路由
├── agents/      (7个Agent)    # AI 员工核心逻辑
├── page_modules/ (14个页面)   # Streamlit 页面
├── services/    (13个服务)    # 数据库/规则引擎/LLM/指标计算
├── components/                # UI 组件
└── utils/                     # 工具函数
```

### 7 个 AI Agent 状态

| Agent | 核心逻辑 | UI 页面 |
|-------|---------|---------|
| 广告分析师 | ✅ 完成 | ✅ 完成 |
| 利润风控员 | ✅ 完成 | ✅ 完成 |
| 运营总参谋 | ✅ 完成 | ✅ 完成 |
| 竞品情报员 | ✅ 完成 | ⚠️ 标记"开发中" |
| Listing 策略师 | ✅ 完成 | ⚠️ 标记"开发中" |
| 评论洞察员 | ✅ 完成 | ⚠️ 标记"开发中" |
| 选品决策官 | ✅ 完成 | ✅ 完成 |

### 当前待办
- [ ] 竞品情报员、Listing 策略师、评论洞察员 3 个页面 UI 完善
- [ ] 市场机会库、产品评估报告、报告中心 3 个页面完善

### 关键文件索引
- `config/ai_settings.json` — AI 模型配置 (deepseek-chat, temperature=0.2)
- `.env` — API Key（不提交 Git）
- `database/local.db` — SQLite 数据库（10 张表）
- `rules/` — P0/P1/P2 规则、利润风险规则
- `prompts/` — LLM 提示词模板
- `outputs/` — 生成的报告（Excel/Markdown/JSON）

---

## 修改记录

> 格式：`[日期] [文件] — 改了什么，为什么`
