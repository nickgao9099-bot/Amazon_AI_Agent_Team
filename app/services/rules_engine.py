"""
规则引擎服务模块
实现广告分析和利润风险评估的规则判断
"""

from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np
from dataclasses import dataclass, asdict

from app.utils.constants import Priority, RiskLevel, ActionType, ObjectType, DefaultConfig


@dataclass
class AdRecommendation:
    """广告建议数据类"""
    priority: str
    object_type: str
    object_name: str
    current_metrics: Dict[str, float]
    issue: str
    action: str
    adjustment: str
    reasoning: str
    risk_level: str
    needs_confirmation: bool
    target_acos: float = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class RulesEngine:
    """规则引擎"""
    
    def __init__(
        self,
        target_acos: float = None,
        min_clicks: int = None,
        min_impressions: int = None
    ):
        """
        初始化规则引擎
        
        Args:
            target_acos: 目标 ACoS
            min_clicks: 最小点击数（数据量不足时放宽规则）
            min_impressions: 最小曝光数
        """
        self.target_acos = target_acos or DefaultConfig.DEFAULT_TARGET_ACOS
        self.min_clicks = min_clicks or DefaultConfig.MIN_CLICKS_FOR_ANALYSIS
        self.min_impressions = min_impressions or DefaultConfig.MIN_IMPRESSIONS_FOR_ANALYSIS
    
    def evaluate_keyword(self, row: pd.Series) -> List[AdRecommendation]:
        """
        评估单个关键词/Search Term
        
        Args:
            row: 包含广告数据的行
        
        Returns:
            建议列表（可能为空）
        """
        recommendations = []
        
        # 提取指标
        clicks = int(row.get('clicks', 0))
        impressions = int(row.get('impressions', 0))
        spend = float(row.get('spend', 0))
        sales = float(row.get('sales', 0))
        orders = int(row.get('orders', 0))
        ctr = float(row.get('ctr', 0))
        cvr = float(row.get('cvr', 0))
        acos = float(row.get('acos', 0))
        roas = float(row.get('roas', 0))
        
        keyword = str(row.get('keyword', row.get('match_type', 'Unknown')))
        campaign = str(row.get('campaign', 'Unknown'))
        object_name = f"{campaign} / {keyword}"
        
        # 数据量不足检查
        insufficient_data = clicks < self.min_clicks or impressions < self.min_impressions
        
        # ==================== P0 规则 ====================
        
        # 规则 0.1: 高花费无转化
        if orders == 0 and spend > self.target_acos * 2:
            recommendations.append(AdRecommendation(
                priority=Priority.P0,
                object_type=ObjectType.SEARCH_TERM,
                object_name=object_name,
                current_metrics={
                    'spend': spend,
                    'orders': orders,
                    'acos': acos
                },
                issue=f"花费 ${spend:.2f} 但无任何订单",
                action=ActionType.PAUSE,
                adjustment="立即暂停",
                reasoning=f"0 订单情况下花费 ${spend:.2f}，严重超出预算",
                risk_level=RiskLevel.HIGH,
                needs_confirmation=(spend > 50),  # 高花费需要确认
                target_acos=self.target_acos
            ))
        
        # 规则 0.2: ACoS 严重超标
        elif orders > 0 and acos > self.target_acos * 1.8 and spend > 50:
            recommendations.append(AdRecommendation(
                priority=Priority.P0,
                object_type=ObjectType.KEYWORD,
                object_name=object_name,
                current_metrics={
                    'acos': acos,
                    'spend': spend,
                    'orders': orders
                },
                issue=f"ACoS {acos:.1f}% 远超目标 {self.target_acos}%",
                action=ActionType.LOWER_BID,
                adjustment="降低竞价 25-30%",
                reasoning=f"ACoS 是目标的 {acos/self.target_acos:.1f}倍",
                risk_level=RiskLevel.HIGH,
                needs_confirmation=True,
                target_acos=self.target_acos
            ))
        
        # ==================== P1 规则 ====================
        
        # 规则 1.1: 有转化但 ACoS 偏高
        elif orders > 0 and acos > self.target_acos * 1.2 and acos <= self.target_acos * 1.8:
            recommendations.append(AdRecommendation(
                priority=Priority.P1,
                object_type=ObjectType.KEYWORD,
                object_name=object_name,
                current_metrics={
                    'acos': acos,
                    'spend': spend,
                    'orders': orders
                },
                issue=f"ACoS {acos:.1f}% 略高于目标",
                action=ActionType.LOWER_BID,
                adjustment="降低竞价 10-15%",
                reasoning="ACoS 偏高但有转化，可尝试优化",
                risk_level=RiskLevel.MEDIUM,
                needs_confirmation=False,
                target_acos=self.target_acos
            ))
        
        # 规则 1.2: CTR 高但 CVR 低
        elif ctr > 2.0 and cvr < 3.0 and clicks > 10:
            recommendations.append(AdRecommendation(
                priority=Priority.P1,
                object_type=ObjectType.KEYWORD,
                object_name=object_name,
                current_metrics={
                    'ctr': ctr,
                    'cvr': cvr,
                    'clicks': clicks
                },
                issue=f"CTR {ctr:.1f}% 良好但 CVR {cvr:.1f}% 过低",
                action=ActionType.OBSERVE,
                adjustment="检查 Listing 或考虑否定",
                reasoning="点击多但转化差，可能是流量不精准或 Listing 问题",
                risk_level=RiskLevel.MEDIUM,
                needs_confirmation=False,
                target_acos=self.target_acos
            ))
        
        # 规则 1.3: CVR 高但曝光不足
        elif cvr > 10.0 and impressions < 1000:
            recommendations.append(AdRecommendation(
                priority=Priority.P1,
                object_type=ObjectType.KEYWORD,
                object_name=object_name,
                current_metrics={
                    'cvr': cvr,
                    'impressions': impressions,
                    'orders': orders
                },
                issue=f"CVR {cvr:.1f}% 很高但曝光 {impressions} 不足",
                action=ActionType.RAISE_BID,
                adjustment="提高竞价 15-20%",
                reasoning="转化好但曝光少，错失潜在订单",
                risk_level=RiskLevel.MEDIUM,
                needs_confirmation=False,
                target_acos=self.target_acos
            ))
        
        # ==================== P2 规则 ====================
        
        # 规则 2.1: 数据量不足
        elif insufficient_data:
            recommendations.append(AdRecommendation(
                priority=Priority.P2,
                object_type=ObjectType.SEARCH_TERM,
                object_name=object_name,
                current_metrics={
                    'clicks': clicks,
                    'impressions': impressions
                },
                issue=f"数据量不足 (点击: {clicks}, 曝光: {impressions})",
                action=ActionType.OBSERVE,
                adjustment="继续观察 3-5 天",
                reasoning="数据量不足以做出准确判断",
                risk_level=RiskLevel.LOW,
                needs_confirmation=False,
                target_acos=self.target_acos
            ))
        
        # 规则 2.2: ACoS 接近目标
        elif acos > self.target_acos * 0.9 and acos <= self.target_acos * 1.0:
            recommendations.append(AdRecommendation(
                priority=Priority.P2,
                object_type=ObjectType.KEYWORD,
                object_name=object_name,
                current_metrics={
                    'acos': acos,
                    'target': self.target_acos
                },
                issue=f"ACoS {acos:.1f}% 接近目标",
                action=ActionType.OBSERVE,
                adjustment="密切关注",
                reasoning="接近盈亏平衡，暂不调整",
                risk_level=RiskLevel.LOW,
                needs_confirmation=False,
                target_acos=self.target_acos
            ))
        
        # 正向建议: 表现优秀
        elif acos < self.target_acos * 0.7 and orders > 0:
            recommendations.append(AdRecommendation(
                priority=Priority.P1,
                object_type=ObjectType.KEYWORD,
                object_name=object_name,
                current_metrics={
                    'acos': acos,
                    'roas': roas,
                    'orders': orders
                },
                issue=f"表现优秀，ACoS {acos:.1f}% 远低于目标",
                action=ActionType.RAISE_BID,
                adjustment="可提高竞价 10-20%",
                reasoning="转化效率高，可以适当增加投入",
                risk_level=RiskLevel.LOW,
                needs_confirmation=False,
                target_acos=self.target_acos
            ))
        
        return recommendations
    
    def evaluate_campaign(self, row: pd.Series) -> List[AdRecommendation]:
        """
        评估 Campaign 级别
        
        Args:
            row: Campaign 汇总数据
        
        Returns:
            建议列表
        """
        recommendations = []
        
        spend = float(row.get('spend', 0))
        sales = float(row.get('sales', 0))
        acos = float(row.get('acos', 0))
        orders = int(row.get('orders', 0))
        campaign = str(row.get('campaign', 'Unknown'))
        
        # Campaign 级别高花费低转化
        if spend > 100 and acos > 50 and orders > 0:
            recommendations.append(AdRecommendation(
                priority=Priority.P0,
                object_type=ObjectType.CAMPAIGN,
                object_name=campaign,
                current_metrics={
                    'acos': acos,
                    'spend': spend,
                    'sales': sales,
                    'orders': orders
                },
                issue=f"Campaign ACoS {acos:.1f}%，花费 ${spend:.2f}",
                action=ActionType.PAUSE,
                adjustment="建议暂停该 Campaign",
                reasoning="整体亏损严重，建议审查",
                risk_level=RiskLevel.HIGH,
                needs_confirmation=True,
                target_acos=self.target_acos
            ))
        
        return recommendations
    
    def evaluate_all(self, df: pd.DataFrame) -> List[AdRecommendation]:
        """
        评估所有数据
        
        Args:
            df: 包含广告指标的数据
        
        Returns:
            所有建议列表
        """
        all_recommendations = []
        
        # 评估每行数据
        for _, row in df.iterrows():
            recs = self.evaluate_keyword(row)
            all_recommendations.extend(recs)
        
        # 如果有 campaign 汇总数据，也评估
        if 'campaign' in df.columns:
            # 按 campaign 分组后评估
            pass  # Campaign 级别评估暂不实现
        
        # 按优先级排序
        priority_order = {Priority.P0: 0, Priority.P1: 1, Priority.P2: 2}
        all_recommendations.sort(key=lambda x: priority_order.get(x.priority, 3))
        
        return all_recommendations


class ProfitRulesEngine:
    """利润规则引擎"""
    
    def __init__(
        self,
        safe_margin: float = None,
        daily_loss_limit: float = 50
    ):
        """
        初始化利润规则引擎
        
        Args:
            safe_margin: 安全毛利率
            daily_loss_limit: 单 SKU 日亏损上限
        """
        self.safe_margin = safe_margin or DefaultConfig.DEFAULT_SAFE_MARGIN
        self.daily_loss_limit = daily_loss_limit
    
    def evaluate_sku(
        self,
        sku_row: pd.Series,
        ad_data: pd.Series = None
    ) -> Dict[str, Any]:
        """
        评估 SKU 利润风险
        
        Args:
            sku_row: SKU 成本数据
            ad_data: 广告数据（可选）
        
        Returns:
            风险评估结果
        """
        result = {
            'sku': str(sku_row.get('sku', sku_row.get('product_name', 'Unknown'))),
            'selling_price': float(sku_row.get('selling_price', 0)),
            'product_cost': float(sku_row.get('product_cost', 0)),
            'margin_rate': float(sku_row.get('margin_rate', 0)),
            'affordable_acos': float(sku_row.get('affordable_acos', 0)),
            'current_acos': 0,
            'risk_level': RiskLevel.LOW,
            'risk_status': '安全',
            'issues': [],
            'recommendations': [],
            'needs_confirmation': False
        }
        
        # 获取当前 ACoS（如果有广告数据）
        if ad_data is not None:
            result['current_acos'] = float(ad_data.get('acos', 0))
        
        current_acos = result['current_acos']
        affordable_acos = result['affordable_acos']
        margin_rate = result['margin_rate']
        
        # ==================== 风险评估 ====================
        
        # 毛利率过低
        if margin_rate < 15:
            result['risk_level'] = RiskLevel.HIGH
            result['risk_status'] = '高风险'
            result['issues'].append(f"毛利率仅 {margin_rate:.1f}%，不适合激进投放")
            result['recommendations'].append("降低产品成本或调整售价后再考虑广告投放")
            result['needs_confirmation'] = True
        
        # 严重亏损
        elif current_acos > affordable_acos * 1.5:
            result['risk_level'] = RiskLevel.HIGH
            result['risk_status'] = '高风险'
            loss_rate = current_acos - affordable_acos
            result['issues'].append(f"ACoS {current_acos:.1f}% 超可承受值 {affordable_acos:.1f}% {loss_rate:.1f}个百分点")
            result['recommendations'].append("立即暂停或大幅降低竞价")
            result['needs_confirmation'] = True
        
        # 中度风险
        elif current_acos > affordable_acos:
            result['risk_level'] = RiskLevel.MEDIUM
            result['risk_status'] = '中风险'
            result['issues'].append(f"ACoS {current_acos:.1f}% 略超可承受值")
            result['recommendations'].append("优化广告效率或适当降低竞价")
        
        # 观察
        elif current_acos > affordable_acos * 0.8:
            result['risk_level'] = RiskLevel.MEDIUM
            result['risk_status'] = '观察'
            result['issues'].append("接近盈亏平衡")
            result['recommendations'].append("密切关注，暂不调整")
        
        # 安全
        else:
            result['risk_level'] = RiskLevel.LOW
            result['risk_status'] = '安全'
            result['issues'].append("广告盈利在可承受范围内")
            if current_acos > 0:
                result['recommendations'].append("表现良好，可适度增加投入")
        
        return result
    
    def evaluate_all_skus(
        self,
        sku_df: pd.DataFrame,
        ad_df: pd.DataFrame = None
    ) -> List[Dict[str, Any]]:
        """
        评估所有 SKU
        
        Args:
            sku_df: SKU 成本数据
            ad_df: 广告数据（可选）
        
        Returns:
            所有 SKU 的评估结果
        """
        results = []
        
        for _, row in sku_df.iterrows():
            # 如果有对应的广告数据
            ad_data = None
            if ad_df is not None and 'sku' in ad_df.columns:
                sku_val = row.get('sku', '')
                matching_ad = ad_df[ad_df.get('sku', '') == sku_val]
                if not matching_ad.empty:
                    ad_data = matching_ad.iloc[0]
            
            result = self.evaluate_sku(row, ad_data)
            results.append(result)
        
        # 按风险等级排序
        risk_order = {RiskLevel.HIGH: 0, RiskLevel.MEDIUM: 1, RiskLevel.LOW: 2}
        results.sort(key=lambda x: risk_order.get(x['risk_level'], 3))
        
        return results


def generate_recommendations(df: pd.DataFrame, target_acos: float = None) -> List[AdRecommendation]:
    """生成广告建议的便捷函数"""
    engine = RulesEngine(target_acos=target_acos)
    return engine.evaluate_all(df)


def evaluate_profit_risk(sku_df: pd.DataFrame, ad_df: pd.DataFrame = None) -> List[Dict[str, Any]]:
    """评估利润风险的便捷函数"""
    engine = ProfitRulesEngine()
    return engine.evaluate_all_skus(sku_df, ad_df)
