"""
产品报告生成服务
生成 Markdown 和 Excel 选品决策报告
"""

import os
import json
from datetime import datetime
from typing import Dict, Any, List


class ProductReportGenerator:
    """产品报告生成器"""
    
    def __init__(self, output_dir: str = None):
        if output_dir is None:
            project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            output_dir = os.path.join(project_root, 'outputs', 'product_reports')
        
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_markdown_report(
        self,
        product_info: Dict[str, Any],
        market_data: Dict[str, Any],
        profit_data: Dict[str, Any],
        scoring_result: Dict[str, Any],
        competitor_data: List[Dict] = None
    ) -> str:
        """生成 Markdown 报告"""
        
        product_name = product_info.get('product_name', '未命名产品')
        date_str = datetime.now().strftime('%Y%m%d')
        filename = f"product_decision_report_{product_name.replace(' ', '_')}_{date_str}.md"
        filepath = os.path.join(self.output_dir, filename)
        
        # 构建报告内容
        report = self._build_markdown_content(
            product_info, market_data, profit_data, scoring_result, competitor_data
        )
        
        # 写入文件
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report)
        
        return filepath
    
    def _build_markdown_content(
        self,
        product_info: Dict[str, Any],
        market_data: Dict[str, Any],
        profit_data: Dict[str, Any],
        scoring_result: Dict[str, Any],
        competitor_data: List[Dict] = None
    ) -> str:
        """构建 Markdown 内容"""
        
        product_name = product_info.get('product_name', '未命名产品')
        total_score = scoring_result.get('total_score', 0)
        decision = scoring_result.get('decision', 'Unknown')
        risk_level = scoring_result.get('risk_level', 'Unknown')
        scores = scoring_result.get('scores', {})
        
        # 决策表情
        decision_emoji = {'Go': '✅', 'Test': '🧪', 'Hold': '⏸️', 'No-Go': '❌'}.get(decision, '❓')
        
        content = f"""# 选品决策报告

## {product_name}

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}

---

## 一、最终决策

| 项目 | 内容 |
|------|------|
| 产品名称 | {product_name} |
| 总评分 | {total_score}/100 |
| 最终结论 | {decision_emoji} {decision} |
| 风险等级 | {risk_level} |

### 决策说明

{scoring_result.get('decision_reason', '暂无')}

---

## 二、六维评分

| 维度 | 权重 | 得分 | 加权分 |
|------|------|------|--------|
| 需求真实性 | 20% | {scores.get('demand_reality', 0):.1f}/10 | {scores.get('demand_reality', 0) * 2:.1f} |
| 市场空间 | 15% | {scores.get('market_potential', 0):.1f}/10 | {scores.get('market_potential', 0) * 1.5:.1f} |
| 竞争强度 | 20% | {scores.get('competition_difficulty', 0):.1f}/10 | {scores.get('competition_difficulty', 0) * 2:.1f} |
| 差异化机会 | 20% | {scores.get('differentiation_opportunity', 0):.1f}/10 | {scores.get('differentiation_opportunity', 0) * 2:.1f} |
| 利润空间 | 15% | {scores.get('profit_potential', 0):.1f}/10 | {scores.get('profit_potential', 0) * 1.5:.1f} |
| 合规与风险 | 10% | {scores.get('compliance_risk', 0):.1f}/10 | {scores.get('compliance_risk', 0) * 1:.1f} |
| **总分** | **100%** | - | **{total_score:.1f}** |

---

## 三、产品基础信息

| 项目 | 内容 |
|------|------|
| 产品名称 | {product_info.get('product_name', '-')} |
| 目标站点 | {product_info.get('target_market', '-')} |
| 目标类目 | {product_info.get('category', '-')} |
| 核心关键词 | {product_info.get('core_keywords', '-')} |
| 预计售价 | ${product_info.get('target_price', '-')} |
| 目标用户 | {product_info.get('target_users', '-')} |
| 核心卖点 | {product_info.get('core_selling_points', '-')} |
| 供应链优势 | {product_info.get('supply_chain_advantage', '-')} |

---

## 四、利润测算

| 项目 | 金额 (USD) |
|------|-----------|
| 预计售价 | ${profit_data.get('target_price', 0):.2f} |
| 产品成本 | ${profit_data.get('product_cost', 0):.2f} |
| 包装成本 | ${profit_data.get('packaging_cost', 0):.2f} |
| 头程成本 | ${profit_data.get('shipping_cost', 0):.2f} |
| FBA 费用 | ${profit_data.get('fba_fee', 0):.2f} |
| 平台佣金 ({profit_data.get('referral_fee_rate', 15)}%) | ${profit_data.get('referral_fee', 0):.2f} |
| **总成本** | **${profit_data.get('total_cost', 0):.2f}** |
| **单件毛利** | **${profit_data.get('unit_profit', 0):.2f}** |
| **毛利率** | **{profit_data.get('profit_margin', 0):.1f}%** |
| 盈亏平衡 ACoS | {profit_data.get('break_even_acos', 0):.1f}% |
| 安全 ACoS | {profit_data.get('safe_acos', 0):.1f}% |

---

## 五、市场数据

| 项目 | 数据 |
|------|------|
| 核心关键词月搜索量 | {market_data.get('keyword_search_volume', '-')} |
| ABA 排名 | {market_data.get('aba_rank', '-')} |
| Top 10 平均售价 | ${market_data.get('top10_avg_price', '-')} |
| Top 10 平均 Review | {market_data.get('top10_avg_reviews', '-')} |
| Top 10 平均 Rating | {market_data.get('top10_avg_rating', '-')} |
| Top 10 预估月销量 | {market_data.get('top10_avg_monthly_sales', '-')} |
| 是否有品牌垄断 | {market_data.get('has_brand_monopoly', '-')} |
| 是否有合规门槛 | {market_data.get('has_compliance_barrier', '-')} |
| 是否有季节性 | {market_data.get('has_seasonality', '-')} |

---

## 六、核心机会

{self._format_list(scoring_result.get('opportunities', ['差异化切入点清晰', '市场需求稳定']))}

---

## 七、核心风险

{self._format_list(scoring_result.get('risks', ['竞争强度偏高', '广告成本可能超预期']))}

---

## 八、行动建议

{self._format_list(scoring_result.get('recommendations', []))}

---

## 九、需要老板确认的问题

1. 是否批准进入该产品测试？
2. 首批测试预算是否接受 ${profit_data.get('target_price', 0) * 200:.0f} - ${profit_data.get('target_price', 0) * 500:.0f}？
3. 是否安排供应链样品确认？

---

*报告由 Amazon AI 运营作战室 - 选品决策官 Agent 自动生成*
"""
        
        return content
    
    def _format_list(self, items: List[str]) -> str:
        """格式化列表"""
        if not items:
            return "暂无"
        return "\n".join([f"{i+1}. {item}" for i, item in enumerate(items)])
    
    def generate_excel_report(
        self,
        product_info: Dict[str, Any],
        market_data: Dict[str, Any],
        profit_data: Dict[str, Any],
        scoring_result: Dict[str, Any],
        competitor_data: List[Dict] = None
    ) -> str:
        """生成 Excel 报告"""
        try:
            import pandas as pd
            
            product_name = product_info.get('product_name', '未命名产品')
            date_str = datetime.now().strftime('%Y%m%d')
            filename = f"product_decision_report_{product_name.replace(' ', '_')}_{date_str}.xlsx"
            filepath = os.path.join(self.output_dir, filename)
            
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                # Sheet 1: 产品基础信息
                df_info = pd.DataFrame([{
                    '产品名称': product_info.get('product_name', ''),
                    '目标站点': product_info.get('target_market', ''),
                    '目标类目': product_info.get('category', ''),
                    '核心关键词': product_info.get('core_keywords', ''),
                    '预计售价': product_info.get('target_price', ''),
                    '产品成本': product_info.get('product_cost', ''),
                    '包装成本': product_info.get('packaging_cost', ''),
                    '头程成本': product_info.get('shipping_cost', ''),
                    'FBA Fee': product_info.get('fba_fee', ''),
                    '目标用户': product_info.get('target_users', ''),
                    '核心卖点': product_info.get('core_selling_points', ''),
                    '供应链优势': product_info.get('supply_chain_advantage', ''),
                    '差异化方向': product_info.get('differentiation_direction', ''),
                    '备注': product_info.get('notes', '')
                }])
                df_info.T.to_excel(writer, sheet_name='产品基础信息', header=False)
                
                # Sheet 2: 市场数据
                df_market = pd.DataFrame([{
                    '核心关键词月搜索量': market_data.get('keyword_search_volume', ''),
                    'ABA 排名': market_data.get('aba_rank', ''),
                    'Top 10 平均售价': market_data.get('top10_avg_price', ''),
                    'Top 10 平均 Review': market_data.get('top10_avg_reviews', ''),
                    'Top 10 平均 Rating': market_data.get('top10_avg_rating', ''),
                    'Top 10 预估月销量': market_data.get('top10_avg_monthly_sales', ''),
                    '主流价格带': market_data.get('main_price_range', ''),
                    '新品数量': market_data.get('new_product_count', ''),
                    '是否有季节性': market_data.get('has_seasonality', ''),
                    '是否有品牌垄断': market_data.get('has_brand_monopoly', ''),
                    '是否有合规门槛': market_data.get('has_compliance_barrier', '')
                }])
                df_market.T.to_excel(writer, sheet_name='市场数据', header=False)
                
                # Sheet 3: 竞品数据
                if competitor_data:
                    df_comp = pd.DataFrame(competitor_data)
                    df_comp.to_excel(writer, sheet_name='竞品数据', index=False)
                
                # Sheet 4: 利润测算
                df_profit = pd.DataFrame([{
                    '项目': ['预计售价', '产品成本', '包装成本', '头程成本', 'FBA Fee', 
                           '平台佣金', '总成本', '单件毛利', '毛利率', '盈亏平衡 ACoS', '安全 ACoS'],
                    '金额 (USD)': [
                        profit_data.get('target_price', 0),
                        profit_data.get('product_cost', 0),
                        profit_data.get('packaging_cost', 0),
                        profit_data.get('shipping_cost', 0),
                        profit_data.get('fba_fee', 0),
                        profit_data.get('referral_fee', 0),
                        profit_data.get('total_cost', 0),
                        profit_data.get('unit_profit', 0),
                        f"{profit_data.get('profit_margin', 0):.1f}%",
                        f"{profit_data.get('break_even_acos', 0):.1f}%",
                        f"{profit_data.get('safe_acos', 0):.1f}%"
                    ]
                }])
                df_profit.to_excel(writer, sheet_name='利润测算', index=False)
                
                # Sheet 5: 六维评分
                scores = scoring_result.get('scores', {})
                weights = scoring_result.get('weights', {})
                df_scores = pd.DataFrame({
                    '维度': ['需求真实性', '市场空间', '竞争强度', '差异化机会', '利润空间', '合规与风险'],
                    '得分': [
                        scores.get('demand_reality', 0),
                        scores.get('market_potential', 0),
                        scores.get('competition_difficulty', 0),
                        scores.get('differentiation_opportunity', 0),
                        scores.get('profit_potential', 0),
                        scores.get('compliance_risk', 0)
                    ],
                    '权重': [
                        f"{weights.get('demand_reality', 0.2)*100:.0f}%",
                        f"{weights.get('market_potential', 0.15)*100:.0f}%",
                        f"{weights.get('competition_difficulty', 0.2)*100:.0f}%",
                        f"{weights.get('differentiation_opportunity', 0.2)*100:.0f}%",
                        f"{weights.get('profit_potential', 0.15)*100:.0f}%",
                        f"{weights.get('compliance_risk', 0.1)*100:.0f}%"
                    ],
                    '加权分': [
                        scores.get('demand_reality', 0) * 2,
                        scores.get('market_potential', 0) * 1.5,
                        scores.get('competition_difficulty', 0) * 2,
                        scores.get('differentiation_opportunity', 0) * 2,
                        scores.get('profit_potential', 0) * 1.5,
                        scores.get('compliance_risk', 0) * 1
                    ]
                })
                df_scores.to_excel(writer, sheet_name='六维评分', index=False)
                
                # Sheet 6: 决策建议
                df_decision = pd.DataFrame({
                    '项目': ['总评分', '最终结论', '风险等级', '核心机会', '核心风险', '行动建议'],
                    '内容': [
                        f"{scoring_result.get('total_score', 0):.1f}/100",
                        scoring_result.get('decision', 'Unknown'),
                        scoring_result.get('risk_level', 'Unknown'),
                        '; '.join(scoring_result.get('opportunities', [])[:3]),
                        '; '.join(scoring_result.get('risks', [])[:3]),
                        '; '.join(scoring_result.get('recommendations', [])[:3])
                    ]
                })
                df_decision.to_excel(writer, sheet_name='决策建议', index=False)
            
            return filepath
            
        except ImportError:
            print("Warning: pandas or openpyxl not installed, skipping Excel export")
            return None
