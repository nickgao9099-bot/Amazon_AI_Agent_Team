"""
指标计算服务模块
计算广告核心指标和利润相关指标
"""

from typing import Dict, List, Optional, Any, Tuple
import pandas as pd
import numpy as np

from app.utils.constants import DefaultConfig


class MetricsCalculator:
    """指标计算服务"""
    
    def __init__(self, target_acos: float = None, safe_margin: float = None):
        """
        初始化计算器
        
        Args:
            target_acos: 目标 ACoS（百分比）
            safe_margin: 安全毛利率（百分比）
        """
        self.target_acos = target_acos or DefaultConfig.DEFAULT_TARGET_ACOS
        self.safe_margin = safe_margin or DefaultConfig.DEFAULT_SAFE_MARGIN
    
    def calculate_ad_metrics(self, row: pd.Series) -> Dict[str, float]:
        """
        计算单行广告指标
        
        Args:
            row: 包含 impressions, clicks, spend, sales, orders 的 Series
        
        Returns:
            指标字典
        """
        impressions = float(row.get('impressions', 0))
        clicks = int(row.get('clicks', 0))
        spend = float(row.get('spend', 0))
        sales = float(row.get('sales', 0))
        orders = int(row.get('orders', 0))
        
        # CTR = Clicks / Impressions
        ctr = (clicks / impressions * 100) if impressions > 0 else 0
        
        # CPC = Spend / Clicks
        cpc = (spend / clicks) if clicks > 0 else 0
        
        # CVR = Orders / Clicks
        cvr = (orders / clicks * 100) if clicks > 0 else 0
        
        # ACoS = Spend / Sales
        acos = (spend / sales * 100) if sales > 0 else 0
        
        # ROAS = Sales / Spend
        roas = (sales / spend) if spend > 0 else 0
        
        return {
            'impressions': impressions,
            'clicks': clicks,
            'spend': spend,
            'sales': sales,
            'orders': orders,
            'ctr': round(ctr, 2),
            'cpc': round(cpc, 2),
            'cvr': round(cvr, 2),
            'acos': round(acos, 2),
            'roas': round(roas, 2)
        }
    
    def calculate_sku_metrics(self, row: pd.Series) -> Dict[str, Any]:
        """
        计算 SKU 利润指标
        
        Args:
            row: SKU 成本数据
        
        Returns:
            利润指标字典
        """
        selling_price = float(row.get('selling_price', 0))
        product_cost = float(row.get('product_cost', 0))
        fba_fee = float(row.get('fba_fee', 0))
        referral_fee = float(row.get('referral_fee', 0))
        shipping_cost = float(row.get('shipping_cost', 0))
        other_cost = float(row.get('other_cost', 0))
        
        # 总成本
        total_cost = product_cost + fba_fee + referral_fee + shipping_cost + other_cost
        
        # 单件毛利
        profit = selling_price - total_cost
        
        # 毛利率
        margin_rate = (profit / selling_price * 100) if selling_price > 0 else 0
        
        # 可承受广告费率 = 毛利率 - 安全毛利率
        affordable_ad_rate = margin_rate - self.safe_margin
        
        # 可承受 ACoS
        affordable_acos = affordable_ad_rate
        
        return {
            'selling_price': selling_price,
            'total_cost': round(total_cost, 2),
            'profit': round(profit, 2),
            'margin_rate': round(margin_rate, 2),
            'affordable_ad_rate': round(affordable_ad_rate, 2),
            'affordable_acos': round(affordable_acos, 2)
        }
    
    def calculate_campaign_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        计算 Campaign 汇总指标
        
        Args:
            df: 包含广告数据的 DataFrame
        
        Returns:
            汇总指标字典
        """
        # 按 Campaign 分组汇总
        if 'campaign' in df.columns:
            agg_spec = {}
            for c in ['impressions', 'clicks', 'spend', 'sales', 'orders']:
                if c in df.columns:
                    agg_spec[c] = 'sum'
            grouped = df.groupby('campaign').agg(agg_spec).reset_index()
        else:
            grouped = pd.DataFrame([{
                'campaign': 'All',
                'impressions': df['impressions'].sum() if 'impressions' in df.columns else 0,
                'clicks': df['clicks'].sum() if 'clicks' in df.columns else 0,
                'spend': df['spend'].sum() if 'spend' in df.columns else 0,
                'sales': df['sales'].sum() if 'sales' in df.columns else 0,
                'orders': df['orders'].sum() if 'orders' in df.columns else 0
            }])
        
        # 计算汇总指标
        summary = {
            'total_campaigns': len(grouped),
            'total_impressions': int(grouped['impressions'].sum()),
            'total_clicks': int(grouped['clicks'].sum()),
            'total_spend': round(grouped['spend'].sum(), 2),
            'total_sales': round(grouped['sales'].sum(), 2),
            'total_orders': int(grouped['orders'].sum()),
            'overall_ctr': 0,
            'overall_cvr': 0,
            'overall_acos': 0,
            'overall_roas': 0,
            'campaigns': []
        }
        
        # 计算总体指标
        if summary['total_impressions'] > 0:
            summary['overall_ctr'] = round(summary['total_clicks'] / summary['total_impressions'] * 100, 2)
        
        if summary['total_clicks'] > 0:
            summary['overall_cvr'] = round(summary['total_orders'] / summary['total_clicks'] * 100, 2)
            summary['overall_cpc'] = round(summary['total_spend'] / summary['total_clicks'], 2)
        
        if summary['total_sales'] > 0:
            summary['overall_acos'] = round(summary['total_spend'] / summary['total_sales'] * 100, 2)
        
        if summary['total_spend'] > 0:
            summary['overall_roas'] = round(summary['total_sales'] / summary['total_spend'], 2)
        
        # 每个 Campaign 的指标
        for _, row in grouped.iterrows():
            campaign_metrics = self.calculate_ad_metrics(row)
            campaign_metrics['campaign'] = row['campaign']
            summary['campaigns'].append(campaign_metrics)
        
        return summary
    
    def compare_with_target(self, current_acos: float) -> Dict[str, Any]:
        """
        与目标值比较
        
        Args:
            current_acos: 当前 ACoS
        
        Returns:
            比较结果
        """
        ratio = current_acos / self.target_acos if self.target_acos > 0 else 0
        
        if ratio > 1.5:
            status = 'critical'
            level = '高'
            color = 'red'
        elif ratio > 1.0:
            status = 'warning'
            level = '中'
            color = 'orange'
        elif ratio > 0.8:
            status = 'caution'
            level = '低'
            color = 'yellow'
        else:
            status = 'good'
            level = '安全'
            color = 'green'
        
        return {
            'current_acos': current_acos,
            'target_acos': self.target_acos,
            'ratio': round(ratio, 2),
            'status': status,
            'level': level,
            'color': color,
            'gap': round(current_acos - self.target_acos, 2)
        }
    
    def calculate_bid_adjustment(
        self,
        current_acos: float,
        target_acos: float = None
    ) -> Dict[str, Any]:
        """
        计算建议的竞价调整幅度
        
        Args:
            current_acos: 当前 ACoS
            target_acos: 目标 ACoS
        
        Returns:
            调整建议
        """
        if target_acos is None:
            target_acos = self.target_acos
        
        ratio = current_acos / target_acos if target_acos > 0 else 0
        
        if ratio > 2.0:
            adjustment = -30  # 大幅降低
            action = '立即降低竞价'
        elif ratio > 1.5:
            adjustment = -20  # 中幅降低
            action = '降低竞价'
        elif ratio > 1.2:
            adjustment = -10  # 小幅降低
            action = '小幅降低竞价'
        elif ratio < 0.5:
            adjustment = 20  # 大幅提高
            action = '可以提高竞价'
        elif ratio < 0.8:
            adjustment = 10  # 小幅提高
            action = '可以小幅提高竞价'
        else:
            adjustment = 0
            action = '维持当前竞价'
        
        return {
            'current_acos': current_acos,
            'target_acos': target_acos,
            'ratio': round(ratio, 2),
            'adjustment_percent': adjustment,
            'action': action
        }


def calculate_all_metrics(df: pd.DataFrame, target_acos: float = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    计算所有指标的便捷函数
    
    Args:
        df: 广告数据 DataFrame
        target_acos: 目标 ACoS
    
    Returns:
        (添加了指标的 DataFrame, 汇总信息)
    """
    calculator = MetricsCalculator(target_acos=target_acos)
    
    # 计算每行指标
    metrics_list = []
    for _, row in df.iterrows():
        metrics = calculator.calculate_ad_metrics(row)
        metrics_list.append(metrics)
    
    # 合并到原 DataFrame（只追加新指标列，避免重复列名）
    metrics_df = pd.DataFrame(metrics_list)
    metric_cols = [c for c in metrics_df.columns if c not in df.columns]
    if metric_cols:
        df_result = pd.concat([df.reset_index(drop=True), metrics_df[metric_cols].reset_index(drop=True)], axis=1)
    else:
        df_result = df.copy()
    
    # 计算汇总
    summary = calculator.calculate_campaign_summary(df)
    
    return df_result, summary


def calculate_sku_profit(df: pd.DataFrame, target_acos: float = None) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    计算 SKU 利润的便捷函数
    
    Args:
        df: SKU 成本数据 DataFrame
        target_acos: 目标 ACoS
    
    Returns:
        (添加了利润指标的 DataFrame, 汇总信息)
    """
    calculator = MetricsCalculator(target_acos=target_acos)
    
    # 计算每行指标
    metrics_list = []
    for _, row in df.iterrows():
        metrics = calculator.calculate_sku_metrics(row)
        metrics_list.append(metrics)
    
    # 合并
    metrics_df = pd.DataFrame(metrics_list)
    df_result = pd.concat([df.reset_index(drop=True), metrics_df], axis=1)
    
    # 统计
    stats = {
        'total_skus': len(df),
        'profitable_skus': len(df_result[df_result['profit'] > 0]),
        'unprofitable_skus': len(df_result[df_result['profit'] <= 0]),
        'avg_margin': round(df_result['margin_rate'].mean(), 2) if len(df_result) > 0 else 0
    }
    
    return df_result, stats
