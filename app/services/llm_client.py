"""
LLM 客户端服务模块
预留 OpenAI API 接口
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime
import json

# 预留 OpenAI 导入（v0.1 暂不使用）
# from openai import OpenAI


class LLMClient:
    """LLM 客户端（预留）"""
    
    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini"):
        """
        初始化 LLM 客户端
        
        Args:
            api_key: OpenAI API Key，从环境变量或 .env 读取
            model: 使用的模型
        """
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        self.model = model
        self.enabled = False  # v0.1 暂不启用
        
        # 预留: 如果有 API Key，可以启用
        # if self.api_key:
        #     self.client = OpenAI(api_key=self.api_key)
        #     self.enabled = True
    
    def is_enabled(self) -> bool:
        """检查是否已启用"""
        return self.enabled
    
    def generate_briefing(
        self,
        ads_summary: Dict[str, Any],
        profit_summary: Dict[str, Any],
        recommendations: List[Dict[str, Any]]
    ) -> str:
        """
        生成老板简报
        
        Args:
            ads_summary: 广告汇总数据
            profit_summary: 利润汇总数据
            recommendations: 建议列表
        
        Returns:
            简报内容
        """
        if not self.enabled:
            return self._generate_briefing_template(ads_summary, profit_summary, recommendations)
        
        # 预留: 调用 OpenAI API
        # prompt = self._build_briefing_prompt(ads_summary, profit_summary, recommendations)
        # response = self.client.chat.completions.create(
        #     model=self.model,
        #     messages=[
        #         {"role": "system", "content": "你是一位经验丰富的Amazon运营总监..."},
        #         {"role": "user", "content": prompt}
        #     ],
        #     temperature=0.7
        # )
        # return response.choices[0].message.content
    
    def _generate_briefing_template(
        self,
        ads_summary: Dict[str, Any],
        profit_summary: Dict[str, Any],
        recommendations: List[Dict[str, Any]]
    ) -> str:
        """
        使用模板生成简报（v0.1 使用模板）
        
        此方法将在 v0.2 被 OpenAI API 调用替代
        """
        today = datetime.now().strftime('%Y-%m-%d')
        
        # 提取关键数据
        total_campaigns = ads_summary.get('total_campaigns', 0)
        total_spend = ads_summary.get('total_spend', 0)
        total_sales = ads_summary.get('total_sales', 0)
        overall_acos = ads_summary.get('overall_acos', 0)
        overall_roas = ads_summary.get('overall_roas', 0)
        
        # 按优先级分类建议
        p0_recs = [r for r in recommendations if r.get('priority') == 'P0']
        p1_recs = [r for r in recommendations if r.get('priority') == 'P1']
        pending_approvals = len([r for r in recommendations if r.get('needs_confirmation')])
        
        # 生成报告
        report = f"""# 今日 Amazon AI 运营简报

**日期**: {today}
**生成时间**: {datetime.now().strftime('%H:%M')}

---

## 一、今日概况

| 指标 | 数值 |
|------|------|
| 分析 Campaign 数 | {total_campaigns} |
| 总广告花费 | ${total_spend:,.2f} |
| 总销售额 | ${total_sales:,.2f} |
| 整体 ACoS | {overall_acos:.1f}% |
| 整体 ROAS | {overall_roas:.2f}x |
| 发现 P0 问题 | {len(p0_recs)} 个 |
| 发现 P1 问题 | {len(p1_recs)} 个 |
| 待审批事项 | {pending_approvals} 项 |

---

## 二、今日最重要的 3 个问题

"""
        
        # 添加 P0 问题
        for i, rec in enumerate(p0_recs[:3], 1):
            report += f"""
### {i}. {rec.get('object_name', 'Unknown')}

- **问题**: {rec.get('issue', 'N/A')}
- **动作**: {rec.get('action', 'N/A')}
- **风险等级**: {rec.get('risk_level', 'N/A')}
- **判断依据**: {rec.get('reasoning', 'N/A')}
"""
        
        if not p0_recs:
            report += "\n今日暂无 P0 级别问题，运营状况良好。\n"
        
        report += """

---

## 三、今日建议优先处理的 5 个动作

| 优先级 | 对象 | 动作 | 调整幅度 | 风险 |
|--------|------|------|----------|------|
"""
        
        # 添加前 5 个建议
        for rec in recommendations[:5]:
            report += f"| {rec.get('priority', 'N/A')} | {rec.get('object_name', 'Unknown')[:20]}... | {rec.get('action', 'N/A')} | {rec.get('adjustment', 'N/A')} | {rec.get('risk_level', 'N/A')} |"
        
        report += """

---

## 四、广告端关键发现

"""
        
        if ads_summary:
            report += f"""
- 共分析 **{total_campaigns}** 个广告活动
- 整体 ACoS **{overall_acos:.1f}%**，整体 ROAS **{overall_roas:.2f}x**
- 广告花费合计 **${total_spend:,.2f}**，带来销售 **${total_sales:,.2f}**
"""
            
            if p0_recs:
                report += f"- 发现 **{len(p0_recs)}** 个 P0 问题需要立即处理\n"
            if p1_recs:
                report += f"- 发现 **{len(p1_recs)}** 个 P1 问题需要尽快处理\n"
        else:
            report += "暂无广告数据\n"
        
        report += """

---

## 五、利润端关键风险

"""
        
        if profit_summary:
            high_risk = profit_summary.get('high_risk_count', 0)
            medium_risk = profit_summary.get('medium_risk_count', 0)
            total_skus = profit_summary.get('total_skus', 0)
            
            report += f"""
- 共分析 **{total_skus}** 个 SKU
- 高风险 SKU: **{high_risk}** 个
- 中风险 SKU: **{medium_risk}** 个
"""
        else:
            report += "暂无利润数据\n"
        
        report += f"""

---

## 六、需要老板确认的事项

| 来源 | 对象 | 建议动作 | 风险 |
|------|------|----------|------|
"""
        
        # 添加需要确认的建议
        need_confirm = [r for r in recommendations if r.get('needs_confirmation')]
        if need_confirm:
            for rec in need_confirm[:5]:
                report += f"| {rec.get('source', '广告分析')} | {rec.get('object_name', 'Unknown')[:20]}... | {rec.get('action', 'N/A')} | {rec.get('risk_level', 'N/A')} |\n"
        else:
            report += "\n暂无待确认事项\n"
        
        report += """

---

## 七、建议交给运营执行的事项

"""
        
        can_execute = [r for r in recommendations if not r.get('needs_confirmation')][:5]
        if can_execute:
            for i, rec in enumerate(can_execute, 1):
                report += f"{i}. **{rec.get('action', 'N/A')}** - {rec.get('object_name', 'Unknown')}\n"
        else:
            report += "暂无可直接执行的事项\n"
        
        report += """

---

## 八、明日继续观察项

"""
        
        p2_recs = [r for r in recommendations if r.get('priority') == 'P2']
        if p2_recs:
            for rec in p2_recs[:3]:
                report += f"- {rec.get('object_name', 'Unknown')}: {rec.get('issue', 'N/A')}\n"
        else:
            report += "暂无需要继续观察的项\n"
        
        report += f"""

---

*此报告由 Amazon AI Agent Team 自动生成*
*报告时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        
        return report
    
    def _build_briefing_prompt(
        self,
        ads_summary: Dict[str, Any],
        profit_summary: Dict[str, Any],
        recommendations: List[Dict[str, Any]]
    ) -> str:
        """
        构建简报生成提示词（用于 OpenAI API）
        
        此方法在 v0.2 启用 LLM 时使用
        """
        prompt = f"""
作为 Amazon 运营总监，请根据以下数据生成一份简洁的每日运营简报：

【广告数据】
{json.dumps(ads_summary, indent=2, ensure_ascii=False)}

【利润数据】
{json.dumps(profit_summary, indent=2, ensure_ascii=False)}

【建议列表】
{json.dumps(recommendations, indent=2, ensure_ascii=False)}

请按以下格式生成简报：
1. 今日最重要的 3 个问题
2. 今日建议优先处理的 5 个动作
3. 广告端关键发现
4. 利润端关键风险
5. 需要老板确认的事项
6. 建议交给运营执行的事项
7. 明日继续观察项

要求：
- 简洁明了，每项不超过 100 字
- 突出最重要的信息
- 建议具有可执行性
"""
        return prompt
    
    def summarize_findings(self, data: List[Dict[str, Any]]) -> str:
        """
        汇总发现（预留接口）
        
        v0.2 可用于 AI 辅助分析
        """
        if not self.enabled:
            return f"共发现 {len(data)} 项数据"
        
        # 预留: 调用 OpenAI API 进行汇总
        pass


# 全局实例
_llm_client_instance: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取 LLM 客户端实例"""
    global _llm_client_instance
    if _llm_client_instance is None:
        _llm_client_instance = LLMClient()
    return _llm_client_instance
