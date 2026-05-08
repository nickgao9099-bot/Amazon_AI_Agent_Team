"""
利润测算服务
计算产品成本、利润、毛利率、ACoS 等关键指标
"""

from typing import Dict, Any, Optional


class ProfitCalculator:
    """利润测算器"""
    
    def __init__(self):
        self.data = {}
    
    def calculate(
        self,
        target_price: float,
        product_cost: float,
        packaging_cost: float = 0,
        shipping_cost: float = 0,
        fba_fee: float = 0,
        referral_fee_rate: float = 15,
        target_net_margin: float = 10
    ) -> Dict[str, Any]:
        """
        计算利润模型
        
        Args:
            target_price: 预计售价
            product_cost: 产品成本
            packaging_cost: 包装成本
            shipping_cost: 头程成本
            fba_fee: FBA 费用
            referral_fee_rate: 平台佣金比例 (%)
            target_net_margin: 目标净利率 (%)
        
        Returns:
            利润测算结果字典
        """
        # 计算平台佣金
        referral_fee = target_price * (referral_fee_rate / 100)
        
        # 总成本
        total_cost = product_cost + packaging_cost + shipping_cost + fba_fee + referral_fee
        
        # 单件毛利
        unit_profit = target_price - total_cost
        
        # 毛利率
        profit_margin = (unit_profit / target_price) * 100 if target_price > 0 else 0
        
        # 盈亏平衡 ACoS
        break_even_acos = profit_margin
        
        # 安全 ACoS
        safe_acos = profit_margin - target_net_margin
        
        # 判断利润健康度
        profit_health = self._assess_profit_health(profit_margin, safe_acos)
        
        return {
            'target_price': round(target_price, 2),
            'product_cost': round(product_cost, 2),
            'packaging_cost': round(packaging_cost, 2),
            'shipping_cost': round(shipping_cost, 2),
            'fba_fee': round(fba_fee, 2),
            'referral_fee': round(referral_fee, 2),
            'referral_fee_rate': referral_fee_rate,
            'total_cost': round(total_cost, 2),
            'unit_profit': round(unit_profit, 2),
            'profit_margin': round(profit_margin, 1),
            'break_even_acos': round(break_even_acos, 1),
            'safe_acos': round(safe_acos, 1),
            'target_net_margin': target_net_margin,
            'profit_health': profit_health,
            'is_profitable': unit_profit > 0,
            'has_ad_space': safe_acos > 0
        }
    
    def _assess_profit_health(self, profit_margin: float, safe_acos: float) -> str:
        """评估利润健康度"""
        if profit_margin < 10:
            return 'danger'
        elif profit_margin < 20:
            return 'warning'
        elif safe_acos < 15:
            return 'caution'
        else:
            return 'healthy'
    
    def calculate_from_form(self, form_data: Dict[str, Any]) -> Dict[str, Any]:
        """从表单数据计算利润"""
        return self.calculate(
            target_price=float(form_data.get('target_price', 0)),
            product_cost=float(form_data.get('product_cost', 0)),
            packaging_cost=float(form_data.get('packaging_cost', 0)),
            shipping_cost=float(form_data.get('shipping_cost', 0)),
            fba_fee=float(form_data.get('fba_fee', 0)),
            referral_fee_rate=float(form_data.get('referral_fee_rate', 15)),
            target_net_margin=float(form_data.get('target_net_margin', 10))
        )
    
    def get_profit_suggestion(self, result: Dict[str, Any]) -> str:
        """获取利润建议"""
        profit_margin = result.get('profit_margin', 0)
        safe_acos = result.get('safe_acos', 0)
        
        if profit_margin < 10:
            return "毛利率过低，建议重新评估定价或降低成本"
        elif profit_margin < 20:
            return "毛利率一般，需严格控制广告成本"
        elif safe_acos < 15:
            return "广告空间有限，建议优化转化率或提高客单价"
        else:
            return "利润空间充足，有足够的广告优化空间"
