# Amazon AI Agent 运营工作台 v0.2

> 📋 换 AI 工具后请先读 [DEVLOG.md](./DEVLOG.md) — 3 秒了解最新开发状态

## 功能概述

本地运行的 Amazon 广告运营 AI 助手工作台，帮助跨境电商团队自动化分析广告数据、评估利润风险、生成运营建议。

## 快速启动

### 方式一：使用启动脚本（推荐）

```bash
# 1. 进入项目目录
cd Amazon_AI_Agent_Team

# 2. 给启动脚本执行权限
chmod +x start.command

# 3. 双击 start.command 或在终端运行
./start.command
```

### 方式二：手动启动

```bash
# 1. 进入项目目录
cd Amazon_AI_Agent_Team

# 2. 安装依赖
pip install -r requirements.txt

# 3. 启动应用
streamlit run app/main.py
```

### 4. 打开浏览器

应用启动后，浏览器自动打开 http://localhost:8501

---

## 系统要求

- macOS 10.15+ 或 Windows 10+
- Python 3.9 或更高版本
- 推荐 8GB+ RAM
- 2GB+ 可用磁盘空间

---

## AI 员工团队

### 1. 广告分析师 Agent
- 分析 Amazon 广告报表
- 识别高花费低转化关键词
- 生成广告优化建议

### 2. 利润风控员 Agent
- 评估 SKU 利润状况
- 识别广告亏损风险
- 计算可承受 ACoS

### 3. 运营总参谋 Agent
- 汇总所有分析结果
- 生成老板简报
- 识别冲突建议

### 4. 竞品情报员 Agent
- 竞品价格/特性/评分/BSR 多维度分析
- 竞品策略洞察

### 5. Listing 策略师 Agent
- 标题/要点/描述/关键词/图片 8 维评分
- Listing 优化建议

### 6. 评论洞察员 Agent
- 评论情感分析、投诉识别
- 用户反馈预警

### 7. 选品决策官 Agent
- 六维选品评分（市场/竞品/利润/风险/门槛/时机）
- 新品进入策略报告

---

## 核心功能

- [x] 多报表上传（CSV/XLSX）
- [x] 字段自动识别
- [x] 广告指标计算（CTR/CVR/ACoS/ROAS）
- [x] P0/P1/P2 规则自动判断
- [x] 利润风险评估
- [x] 审批中心
- [x] 老板简报生成
- [x] Excel/Markdown 报告导出

---

## 数据安全

- 所有数据存储在本地
- 不上传原始报表到任何服务器
- API Key 仅保存在本地 .env 文件

---

## 目录结构

```
Amazon_AI_Agent_Team/
├── app/                  # 应用主代码
│   ├── main.py          # 主入口
│   ├── pages/           # 页面组件
│   ├── agents/          # AI Agent 逻辑
│   ├── services/        # 业务服务
│   ├── components/      # UI 组件
│   └── utils/           # 工具函数
├── data/                 # 数据目录
│   ├── raw/             # 原始上传文件
│   ├── processed/       # 清洗后数据
│   └── sample/          # 示例数据
├── config/              # 配置文件
├── rules/               # 业务规则
├── prompts/             # AI 提示词模板
├── outputs/             # 导出报告
└── database/            # SQLite 数据库
```

---

## 常见问题

### Q: 启动报错 "command not found"
确保已安装 Python 和 pip，并添加到 PATH

### Q: 报表上传失败
确认文件格式为 CSV 或 XLSX，且包含必要字段

### Q: 指标计算结果为 0
检查数据中是否有空值或字段名称是否匹配

---

## 更新日志

### v0.2.0 (2026-06-02)
- 7 个 AI Agent 全部完成核心逻辑
- 新增竞品情报员、Listing 策略师、评论洞察员、选品决策官
- 新增 14 个页面模块
- 集成 DeepSeek LLM 深度诊断
- 新增 MCP Server（供 Claude Desktop 调用）

---

## 联系方式

如有问题或建议，请联系开发团队。
