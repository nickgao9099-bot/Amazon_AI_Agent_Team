"""
AI 数字办公室 —— 可视化展示所有 AI 员工工作状态
风格：专业 SaaS、轻卡通、2D 扁平插画
"""

import streamlit as st
from datetime import datetime

# ============================================================
# 全局 CSS（单独注入一次，不塞在 % 格式化串里避免转义坑）
# ============================================================
_DO_CSS = """
<style>
.digital-office-wrap {
    width: 100%;
    background: linear-gradient(180deg, #f8fafc 0%, #eef2ff 100%);
    border: 1px solid #e5e7eb;
    border-radius: 22px;
    padding: 22px;
    margin-bottom: 26px;
    box-shadow: 0 10px 30px rgba(15,23,42,0.04);
}
.office-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 18px;
}
.office-title-block {
    display: flex;
    align-items: center;
    gap: 12px;
}
.office-icon {
    width: 42px; height: 42px;
    border-radius: 14px;
    background: #111827;
    color: white;
    display: flex; align-items: center; justify-content: center;
    font-size: 20px;
    box-shadow: 0 8px 18px rgba(17,24,39,0.18);
}
.office-title {
    font-size: 20px; font-weight: 800; color: #111827; line-height: 1.2;
}
.office-subtitle {
    margin-top: 4px; font-size: 13px; color: #6b7280;
}
.office-live {
    display: flex; align-items: center; gap: 8px;
    padding: 8px 12px; border-radius: 999px;
    background: white; border: 1px solid #e5e7eb;
    font-size: 13px; color: #374151;
}
.live-dot {
    width: 8px; height: 8px; border-radius: 50%;
    background: #22c55e;
    animation: doLivePulse 1.6s infinite;
}
.office-floor {
    position: relative;
    background:
        radial-gradient(circle at 20% 20%, rgba(59,130,246,0.08), transparent 26%),
        radial-gradient(circle at 80% 10%, rgba(168,85,247,0.08), transparent 26%),
        linear-gradient(180deg, rgba(255,255,255,0.72), rgba(255,255,255,0.44));
    border: 1px solid rgba(226,232,240,0.88);
    border-radius: 18px;
    padding: 18px;
    overflow: hidden;
}
.office-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(220px, 1fr));
    gap: 16px;
    position: relative; z-index: 2;
}
.office-director-row {
    margin-top: 16px;
    display: grid;
    grid-template-columns: minmax(260px, 420px);
    justify-content: center;
    position: relative; z-index: 2;
}
.office-agent-card {
    background: rgba(255,255,255,0.92);
    border: 1px solid #e5e7eb;
    border-radius: 18px;
    padding: 16px;
    min-height: 255px;
    box-shadow: 0 8px 22px rgba(15,23,42,0.05);
    transition: all 0.22s ease;
    position: relative;
    overflow: hidden;
}
.office-agent-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 14px 32px rgba(15,23,42,0.08);
}
.office-agent-card::before {
    content: "";
    position: absolute; top: 0; left: 0;
    width: 100%; height: 4px;
}
.agent-blue::before  { background: #3b82f6; }
.agent-green::before { background: #22c55e; }
.agent-cyan::before  { background: #06b6d4; }
.agent-purple::before { background: #8b5cf6; }
.agent-pink::before  { background: #ec4899; }
.agent-orange::before { background: #f59e0b; }
.agent-dark::before  { background: #111827; }

.agent-topline {
    display: flex; gap: 12px; align-items: flex-start; margin-bottom: 14px;
}
.agent-avatar-wrap { flex: 0 0 auto; }

/* SVG 头像容器 */
.agent-avatar-svg {
    width: 46px; height: 46px;
    display: inline-flex; align-items: center; justify-content: center;
    transform-origin: 50% 60%;
    flex-shrink: 0;
}
/* 头像大小 */
.agent-avatar-svg svg {
    width: 46px; height: 46px; overflow: visible;
}
/* 4 种动画状态 */
.agent-avatar-svg.idle {
    animation: avatar-idle 2.8s ease-in-out infinite;
}
.agent-avatar-svg.working {
    animation: avatar-working 0.42s ease-in-out infinite;
}
.agent-avatar-svg.done {
    animation: avatar-done 0.72s cubic-bezier(.2,.9,.3,1.3) 1;
}
.agent-avatar-svg.error {
    animation: avatar-error 0.22s linear infinite;
}

@keyframes avatar-idle {
    0%,100% { transform: translateY(0) scale(1); }
    50% { transform: translateY(-3px) scale(1.018); }
}
@keyframes avatar-working {
    0%,100% { transform: translateX(0) rotate(0deg); }
    25% { transform: translateX(-1.8px) rotate(-1.5deg); }
    75% { transform: translateX(1.8px) rotate(1.5deg); }
}
@keyframes avatar-done {
    0% { transform: translateY(0) scale(1); }
    35% { transform: translateY(-9px) scale(1.08); }
    65% { transform: translateY(2px) scale(.96); }
    100% { transform: translateY(0) scale(1); }
}
@keyframes avatar-error {
    0%,100% { transform: translateX(0); }
    20% { transform: translateX(-4px); }
    40% { transform: translateX(4px); }
    60% { transform: translateX(-3px); }
    80% { transform: translateX(3px); }
}

.agent-main { min-width: 0; flex: 1; }
.agent-name-row {
    display: flex; align-items: center; justify-content: space-between;
    gap: 8px; margin-bottom: 4px;
}
.agent-name {
    font-size: 15px; font-weight: 800; color: #111827; white-space: nowrap;
}
.agent-role {
    font-size: 12px; color: #6b7280; line-height: 1.35;
}
.status-badge {
    display: inline-flex; align-items: center; gap: 5px;
    font-size: 11px; font-weight: 700;
    padding: 4px 8px; border-radius: 999px; white-space: nowrap;
}
.status-dot {
    width: 6px; height: 6px; border-radius: 50%;
    display: inline-block; background: currentColor;
}
.status-running  { background: #eff6ff; color: #2563eb; }
.status-done     { background: #ecfdf5; color: #16a34a; }
.status-approval { background: #fffbeb; color: #d97706; }
.status-error    { background: #fef2f2; color: #dc2626; }
.status-waiting  { background: #f3f4f6; color: #6b7280; }
.status-idle     { background: #f8fafc; color: #64748b; }
.status-dev      { background: #f5f3ff; color: #7c3aed; }

.desk-scene {
    height: 72px;
    border-radius: 14px;
    background: linear-gradient(180deg, #f9fafb, #eef2f7);
    border: 1px solid #e5e7eb;
    margin-bottom: 14px;
    position: relative;
    padding: 12px;
    overflow: hidden;
}
.monitor {
    width: 86px; height: 48px;
    border-radius: 10px;
    background: white;
    border: 1px solid #dbe2ea;
    padding: 8px;
    box-shadow: inset 0 0 0 1px rgba(255,255,255,0.5);
}
.monitor-bar {
    width: 30px; height: 6px; border-radius: 99px;
    background: #3b82f6; margin-bottom: 7px;
}
.monitor-line {
    width: 58px; height: 5px; border-radius: 99px;
    background: #dbeafe; margin-bottom: 5px;
}
.monitor-line.short { width: 44px; }
.monitor-line.tiny  { width: 28px; }
.desk-label {
    position: absolute; right: 12px; bottom: 12px;
    font-size: 11px; font-weight: 700; color: #64748b;
    background: rgba(255,255,255,0.82);
    border: 1px solid #e5e7eb;
    border-radius: 999px;
    padding: 5px 9px;
}

.agent-task { margin-bottom: 12px; }
.task-label, .finding-label {
    font-size: 11px; color: #9ca3af; font-weight: 700; margin-bottom: 4px;
}
.task-text {
    font-size: 13px; font-weight: 700; color: #374151;
    line-height: 1.35; min-height: 18px;
}

.progress-block { margin-bottom: 12px; }
.progress-head {
    display: flex; align-items: center; justify-content: space-between;
    font-size: 11px; color: #6b7280; margin-bottom: 6px;
}
.progress-head strong { color: #111827; }
.progress-track {
    height: 8px; border-radius: 99px; background: #e5e7eb; overflow: hidden;
}
.progress-fill {
    height: 100%; border-radius: 99px;
    transition: width 0.4s ease;
}
.progress-fill.status-running {
    background: linear-gradient(90deg, #3b82f6, #60a5fa, #3b82f6);
    background-size: 200% 100%;
    animation: doFlow 1.6s linear infinite;
}
.progress-fill.status-done     { background: #22c55e; }
.progress-fill.status-approval { background: #f59e0b; }
.progress-fill.status-error    { background: #ef4444; }
.progress-fill.status-waiting,
.progress-fill.status-idle     { background: #cbd5e1; }
.progress-fill.status-dev      { background: #8b5cf6; }

.finding-box {
    background: #f8fafc;
    border: 1px solid #eef2f7;
    border-radius: 12px;
    padding: 10px;
    min-height: 60px;
}
.finding-text {
    font-size: 12px; line-height: 1.45; color: #475569;
}

.agent-footer {
    margin-top: 10px; display: flex; align-items: center;
    justify-content: space-between;
    font-size: 11px; color: #94a3b8;
}
.agent-footer strong { color: #64748b; }

@keyframes doLivePulse {
    0%   { box-shadow: 0 0 0 0 rgba(59,130,246,0.42); }
    70%  { box-shadow: 0 0 0 8px rgba(59,130,246,0); }
    100% { box-shadow: 0 0 0 0 rgba(59,130,246,0); }
}
@keyframes doFlow {
    0%   { background-position: 0% 50%; }
    100% { background-position: 200% 50%; }
}

@media (max-width: 1400px) {
    .office-grid { grid-template-columns: repeat(3, minmax(220px, 1fr)); }
}
@media (max-width: 1000px) {
    .office-grid { grid-template-columns: repeat(2, minmax(220px, 1fr)); }
}
@media (max-width: 680px) {
    .office-grid { grid-template-columns: 1fr; }
    .office-header { align-items: flex-start; flex-direction: column; gap: 12px; }
}
</style>
"""


# ============================================================
# SVG 卡通头像 HTML 片段（注入到卡片中，配合 CSS 动画 class）
# 每个值是一段完整的 SVG HTML，不含外层 div
# ============================================================
_AVATAR_SVG = {
    "广告分析师": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Research Agent">'
        '<defs><filter id="ds0" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds0)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<rect x="26" y="42" width="28" height="24" rx="13" fill="#4A90E2"/>'
            '<path d="M26 50c5 5 22 5 28 0v14c0 4-4 8-9 8H35c-5 0-9-4-9-8V50Z" fill="#357ABD"/>'
            '<circle cx="40" cy="30" r="19" fill="#FFD7B5"/>'
            '<path d="M22 28c3-13 14-18 26-14 8 3 12 9 11 18-8-6-23-8-37-4Z" fill="#4A90E2"/>'
            '<circle cx="33" cy="31" r="2.3" fill="#1E293B"/><circle cx="46" cy="31" r="2.3" fill="#1E293B"/>'
            '<path d="M35 39c3 2 7 2 10 0" stroke="#9B4B31" stroke-width="2" stroke-linecap="round" fill="none"/>'
            '<circle cx="57" cy="41" r="9" fill="none" stroke="#F39C12" stroke-width="4"/>'
            '<path d="M63 47l8 8" stroke="#F39C12" stroke-width="5" stroke-linecap="round"/>'
            '<path d="M24 49c-5 2-8 6-8 10" stroke="#4A90E2" stroke-width="5" stroke-linecap="round" fill="none"/>'
        '</g></svg>'
    ),

    "利润风控员": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Compliance Agent">'
        '<defs><filter id="ds1" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds1)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<path d="M40 42l15 5v9c0 9-7 14-15 17-8-3-15-8-15-17v-9l15-5Z" fill="#E74C3C"/>'
            '<circle cx="40" cy="30" r="18" fill="#FFD7B5"/>'
            '<path d="M24 28c2-11 10-16 20-15 9 1 14 7 14 16-11-4-22-4-34-1Z" fill="#C0392B"/>'
            '<path d="M31 32h6M43 32h6" stroke="#1E293B" stroke-width="2.3" stroke-linecap="round"/>'
            '<path d="M36 40h8" stroke="#7A3E2B" stroke-width="2" stroke-linecap="round"/>'
            '<path d="M40 48v17M32 54h16" stroke="#F8FAFC" stroke-width="3" stroke-linecap="round"/>'
            '<rect x="55" y="35" width="14" height="5" rx="2" fill="#C0392B"/>'
            '<rect x="58" y="39" width="5" height="14" rx="2" transform="rotate(-45 60.5 46)" fill="#E74C3C"/>'
        '</g></svg>'
    ),

    "竞品情报员": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Competitor Analyst">'
        '<defs><filter id="ds2" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds2)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<rect x="25" y="43" width="30" height="23" rx="12" fill="#2ECC71"/>'
            '<path d="M29 48h22v17H29z" fill="#27AE60" opacity=".45"/>'
            '<circle cx="40" cy="30" r="18" fill="#FFD7B5"/>'
            '<path d="M24 27c2-9 9-15 19-15 9 1 14 6 15 15-11-4-22-4-34 0Z" fill="#27AE60"/>'
            '<circle cx="33" cy="32" r="5" fill="none" stroke="#111827" stroke-width="2"/>'
            '<circle cx="47" cy="32" r="5" fill="none" stroke="#111827" stroke-width="2"/>'
            '<path d="M38 32h4" stroke="#111827" stroke-width="2"/>'
            '<path d="M32 39c4 2 12 2 16 0" stroke="#7A3E2B" stroke-width="2" stroke-linecap="round" fill="none"/>'
            '<rect x="54" y="42" width="14" height="15" rx="3" fill="#ECFDF5"/>'
            '<rect x="57" y="50" width="2" height="4" fill="#27AE60"/>'
            '<rect x="61" y="46" width="2" height="8" fill="#27AE60"/>'
            '<rect x="65" y="48" width="2" height="6" fill="#27AE60"/>'
        '</g></svg>'
    ),

    "Listing 策略师": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Copywriter Agent">'
        '<defs><filter id="ds3" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds3)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<rect x="25" y="42" width="30" height="24" rx="13" fill="#9B59B6"/>'
            '<path d="M30 50c6 4 14 4 20 0v16H30z" fill="#7D3C98" opacity=".45"/>'
            '<circle cx="40" cy="29" r="18" fill="#FFD7B5"/>'
            '<path d="M23 30c1-12 11-19 22-17 9 2 14 8 14 17-7-4-14-5-20-3-7 2-11 3-16 3Z" fill="#9B59B6"/>'
            '<circle cx="33" cy="31" r="2.2" fill="#1E293B"/>'
            '<path d="M45 30c2-1 4-1 6 0" stroke="#1E293B" stroke-width="2" stroke-linecap="round"/>'
            '<path d="M35 39c3 2 7 2 10 0" stroke="#9B4B31" stroke-width="2" stroke-linecap="round" fill="none"/>'
            '<circle cx="29" cy="22" r="3" fill="#E91E8C"/>'
            '<path d="M56 45l10-13 5 4-11 13-6 2 2-6Z" fill="#F8FAFC"/>'
            '<path d="M63 32l5 4" stroke="#E91E8C" stroke-width="3"/>'
            '<path d="M56 45l4 4" stroke="#9B59B6" stroke-width="2"/>'
        '</g></svg>'
    ),

    "评论洞察员": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Image Agent">'
        '<defs>'
        '<linearGradient id="r4" x1="0" x2="1">'
        '<stop offset="0" stop-color="#FF6B6B"/><stop offset=".33" stop-color="#FECA57"/>'
        '<stop offset=".66" stop-color="#1ABC9C"/><stop offset="1" stop-color="#9B59B6"/>'
        '</linearGradient>'
        '<filter id="ds4" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds4)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<rect x="25" y="42" width="30" height="24" rx="13" fill="#FF6B6B"/>'
            '<path d="M27 49h26" stroke="url(#r4)" stroke-width="5" stroke-linecap="round"/>'
            '<circle cx="40" cy="29" r="18" fill="#FFD7B5"/>'
            '<path d="M23 30c1-12 12-19 24-16 8 2 13 8 12 16-8-5-23-5-36 0Z" fill="#FF6B6B"/>'
            '<circle cx="33" cy="31" r="2.1" fill="#1E293B"/>'
            '<circle cx="47" cy="31" r="2.1" fill="#1E293B"/>'
            '<path d="M35 39c3 3 8 3 11 0" stroke="#9B4B31" stroke-width="2" stroke-linecap="round" fill="none"/>'
            '<path d="M55 45c0-7 6-11 12-8 4 2 5 8 1 12-2 3-5 4-8 4h-2c-2 0-3-2-3-4v-4Z" fill="#F8FAFC"/>'
            '<circle cx="61" cy="43" r="2" fill="#FF6B6B"/>'
            '<circle cx="66" cy="45" r="2" fill="#FECA57"/>'
            '<circle cx="60" cy="49" r="2" fill="#1ABC9C"/>'
            '<path d="M20 57l12-13 4 4-12 13-5 1 1-5Z" fill="#F8FAFC"/>'
            '<path d="M30 44l4 4" stroke="#9B59B6" stroke-width="3"/>'
        '</g></svg>'
    ),

    "选品决策官": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Data Analyst">'
        '<defs><filter id="ds5" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds5)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<rect x="25" y="43" width="30" height="23" rx="12" fill="#1ABC9C"/>'
            '<circle cx="40" cy="31" r="18" fill="#FFD7B5"/>'
            '<path d="M24 25h32c-1-9-7-13-16-13s-15 4-16 13Z" fill="#0E7490"/>'
            '<path d="M22 25h36l-5 7H27z" fill="#1ABC9C"/>'
            '<circle cx="33" cy="33" r="2.1" fill="#1E293B"/>'
            '<circle cx="47" cy="33" r="2.1" fill="#1E293B"/>'
            '<path d="M36 40h8" stroke="#7A3E2B" stroke-width="2" stroke-linecap="round"/>'
            '<rect x="57" y="41" width="5" height="16" rx="2.5" fill="#F39C12"/>'
            '<circle cx="59.5" cy="38" r="4" fill="#FECA57"/>'
            '<path d="M20 54h5v9h-5zM27 49h5v14h-5zM34 52h5v11h-5z" fill="#F39C12" opacity=".95"/>'
        '</g></svg>'
    ),

    "运营总参谋": (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="Operations Agent">'
        '<defs><filter id="ds6" x="-20%" y="-20%" width="140%" height="140%">'
        '<feDropShadow dx="0" dy="4" stdDeviation="3" flood-color="#000" flood-opacity=".15"/>'
        '</filter></defs>'
        '<circle cx="40" cy="40" r="31" fill="#0F172A"/>'
        '<g filter="url(#ds6)">'
            '<ellipse cx="40" cy="65" rx="18" ry="5" fill="#020617" opacity=".35"/>'
            '<rect x="25" y="42" width="30" height="24" rx="13" fill="#FF9F43"/>'
            '<path d="M30 50h20v16H30z" fill="#FECA57" opacity=".35"/>'
            '<circle cx="40" cy="30" r="18" fill="#FFD7B5"/>'
            '<path d="M23 28c2-11 11-16 21-15 9 1 14 7 14 15-12-4-23-4-35 0Z" fill="#FF9F43"/>'
            '<path d="M31 32h6M43 32h6" stroke="#1E293B" stroke-width="2.2" stroke-linecap="round"/>'
            '<path d="M35 39c4 2 7 2 11 0" stroke="#7A3E2B" stroke-width="2" stroke-linecap="round" fill="none"/>'
            '<rect x="55" y="43" width="15" height="16" rx="3" fill="#F8FAFC"/>'
            '<path d="M55 48h15" stroke="#FF9F43" stroke-width="2"/>'
            '<path d="M59 40v6M66 40v6" stroke="#FECA57" stroke-width="3" stroke-linecap="round"/>'
            '<path d="M20 58V42" stroke="#FECA57" stroke-width="3" stroke-linecap="round"/>'
            '<path d="M21 43h15l-3 5 3 5H21z" fill="#FF9F43"/>'
        '</g></svg>'
    ),
}


def get_status_meta(status):
    """状态 → (css_class, label)"""
    status = status or "空闲"
    meta = {
        "运行中":   ("status-running",  "运行中"),
        "已完成":   ("status-done",    "已完成"),
        "需要确认": ("status-approval", "需要确认"),
        "异常":     ("status-error",    "异常"),
        "等待数据": ("status-waiting",  "等待数据"),
        "空闲":     ("status-idle",    "空闲"),
        "开发中":   ("status-dev",     "开发中"),
    }
    return meta.get(status, meta["空闲"])


def _status_to_anim_class(status):
    """状态 → CSS 动画 class（idle/working/done/error）"""
    mapping = {
        "运行中":   "working",
        "已完成":   "done",
        "需要确认": "working",
        "异常":     "error",
        "等待数据": "idle",
        "空闲":     "idle",
        "开发中":   "idle",
    }
    return mapping.get(status or "空闲", "idle")


def render_agent_card(agent):
    """返回单个员工卡片的 HTML 字符串（用 % 格式化，避免 f-string 大括号冲突）"""
    name    = agent.get("agent_name", agent.get("name", "AI 员工"))
    status  = agent.get("status") or "空闲"
    task    = agent.get("current_task", agent.get("task")) or "暂无任务"
    raw_prog = agent.get("progress", 0)
    try:
        progress = max(0, min(100, int(raw_prog)))
    except (ValueError, TypeError):
        progress = 0
    finding = agent.get("finding", agent.get("findings")) or "暂无发现"
    updated = agent.get("updated_at", agent.get("last_updated")) or ""

    svg_html   = _AVATAR_SVG.get(name, "")
    anim_class = _status_to_anim_class(status)
    s_class, s_label = get_status_meta(status)

    # 角色描述（不在 _AVATAR_SVG 里也没关系，这里直接查）
    role_map = {
        "广告分析师":   "广告数据诊断与优化建议",
        "利润风控员":   "利润测算与风险预警",
        "竞品情报员":   "竞品监控与策略分析",
        "Listing 策略师": "页面转化与关键词表达",
        "评论洞察员":   "评论痛点与用户洞察",
        "选品决策官":   "新品机会评估与进入策略",
        "运营总参谋":   "汇总判断与老板简报",
    }
    desk_map = {
        "广告分析师":   "关键词 · ACoS · ROAS",
        "利润风控员":   "毛利 · 费用 · 安全 ACoS",
        "竞品情报员":   "价格 · Coupon · Review",
        "Listing 策略师": "标题 · 五点 · A+",
        "评论洞察员":   "差评 · 痛点 · 卖点",
        "选品决策官":   "需求 · 竞争 · 利润",
        "运营总参谋":   "优先级 · 审批 · 简报",
    }
    bg_map = {
        "广告分析师":   "agent-blue",
        "利润风控员":   "agent-green",
        "竞品情报员":   "agent-cyan",
        "Listing 策略师": "agent-purple",
        "评论洞察员":   "agent-pink",
        "选品决策官":   "agent-orange",
        "运营总参谋":   "agent-dark",
    }
    role  = role_map.get(name, "AI 员工")
    desk  = desk_map.get(name, "任务处理中")
    bg    = bg_map.get(name, "agent-blue")

    # --- 用 % 格式化，注意 %% 输出字面百分号 ---
    card = (
        '<div class="office-agent-card %s">'
            '<div class="agent-topline">'
                '<div class="agent-avatar-wrap">'
                    '<div class="agent-avatar-svg %s">%s</div>'
                '</div>'
                '<div class="agent-main">'
                    '<div class="agent-name-row">'
                        '<div class="agent-name">%s</div>'
                        '<div class="status-badge %s"><span class="status-dot"></span>%s</div>'
                    '</div>'
                    '<div class="agent-role">%s</div>'
                '</div>'
            '</div>'
            '<div class="desk-scene">'
                '<div class="monitor">'
                    '<div class="monitor-bar"></div>'
                    '<div class="monitor-line short"></div>'
                    '<div class="monitor-line"></div>'
                    '<div class="monitor-line tiny"></div>'
                '</div>'
                '<div class="desk-label">%s</div>'
            '</div>'
            '<div class="agent-task">'
                '<div class="task-label">当前任务</div>'
                '<div class="task-text">%s</div>'
            '</div>'
            '<div class="progress-block">'
                '<div class="progress-head"><span>进度</span><strong>%s%%</strong></div>'
                '<div class="progress-track">'
                    '<div class="progress-fill %s" style="width:%s%%;"></div>'
                '</div>'
            '</div>'
            '<div class="finding-box">'
                '<div class="finding-label">初步发现</div>'
                '<div class="finding-text">%s</div>'
            '</div>'
            '<div class="agent-footer">'
                '<span>最近更新</span><strong>%s</strong>'
            '</div>'
        '</div>'
    ) % (
        bg,          # 1
        anim_class,   # 2  ← SVG 动画 class
        svg_html,     # 3  ← SVG 片段（含 viewBox 等属性）
        name,         # 4
        s_class,      # 5
        s_label,      # 6
        role,         # 7
        desk,         # 8
        task,         # 9
        progress,     # 10
        s_class,      # 11
        progress,     # 12
        finding,      # 13
        updated,      # 14
    )
    return card


def render_digital_office(agent_states=None):
    """渲染 AI 数字办公室"""

    if not agent_states:
        agent_states = get_mock_agent_states()

    staff    = [a for a in agent_states if a.get("agent_name") != "运营总参谋"]
    director = next((a for a in agent_states if a.get("agent_name") == "运营总参谋"), None)

    staff_html   = "\n".join(render_agent_card(a) for a in staff)
    director_row = ""
    if director:
        director_row = (
            '<div class="office-director-row">'
            + render_agent_card(director)
            + '</div>'
        )

    body = (
        '<div class="digital-office-wrap">'
            '<div class="office-header">'
                '<div class="office-title-block">'
                    '<div class="office-icon">&#127970;</div>'
                    '<div>'
                        '<div class="office-title">AI 数字办公室</div>'
                        '<div class="office-subtitle">查看各个 AI 员工的实时工作状态、任务进度与初步发现</div>'
                    '</div>'
                '</div>'
                '<div class="office-live">'
                    '<span class="live-dot"></span>'
                    '<span>本地运行中 · AI Team Online</span>'
                '</div>'
            '</div>'
            '<div class="office-floor">'
                '<div class="office-grid">%s</div>'
                '%s'
            '</div>'
        '</div>'
    ) % (staff_html, director_row)

    # 分两步：先注入 CSS，再注入 HTML 结构
    st.markdown(_DO_CSS, unsafe_allow_html=True)
    st.markdown(body, unsafe_allow_html=True)


def get_mock_agent_states():
    """没有真实数据时使用的展示数据"""
    return [
        {"agent_name": "广告分析师",   "status": "运行中",   "current_task": "分析搜索词报告与广告活动表现",  "progress": 65, "finding": "已识别 27 条广告建议，其中 3 条需要老板确认",           "updated_at": "刚刚"},
        {"agent_name": "利润风控员",   "status": "已完成",   "current_task": "核算 SKU 毛利与安全 ACoS",        "progress": 100,"finding": "发现 2 个 SKU 接近利润安全线",                            "updated_at": "2 分钟前"},
        {"agent_name": "竞品情报员",   "status": "等待数据", "current_task": "等待竞品 ASIN 数据上传",           "progress": 0,  "finding": "暂无竞品数据",                                               "updated_at": "未开始"},
        {"agent_name": "Listing 策略师","status": "空闲",    "current_task": "等待 Listing 诊断任务",           "progress": 0,  "finding": "暂无任务",                                                   "updated_at": "空闲中"},
        {"agent_name": "评论洞察员",   "status": "开发中",   "current_task": "评论洞察模块开发中",               "progress": 20, "finding": "后续将支持差评痛点聚类",                                     "updated_at": "开发中"},
        {"agent_name": "选品决策官",   "status": "运行中",   "current_task": "生成产品六维评分与进入建议",       "progress": 70, "finding": "当前产品机会倾向 Test，小批量测试",                          "updated_at": "1 分钟前"},
        {"agent_name": "运营总参谋",   "status": "需要确认", "current_task": "汇总各 Agent 结果并生成老板简报",   "progress": 90, "finding": "已生成 5 条老板动作建议，等待确认",                          "updated_at": "刚刚"},
    ]
