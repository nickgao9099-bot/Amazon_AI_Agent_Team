"""
产品评分服务
六维评分模型和决策规则
"""

from typing import Dict, Any, List


class ProductScoringService:
    """产品评分服务"""
    
    # 维度权重
    WEIGHTS = {
        'demand_reality': 0.20,
        'market_potential': 0.15,
        'competition_difficulty': 0.20,
        'differentiation_opportunity': 0.20,
        'profit_potential': 0.15,
        'compliance_risk': 0.10
    }
    
    # 维度名称映射
    DIMENSION_NAMES = {
        'demand_reality': '需求真实性',
        'market_potential': '市场空间',
        'competition_difficulty': '竞争强度',
        'differentiation_opportunity': '差异化机会',
        'profit_potential': '利润空间',
        'compliance_risk': '合规与风险'
    }
    
    def __init__(self):
        self.scores = {}
        self.total_score = 0
        self.decision = ''
        self.risk_level = ''
    
    def calculate_scores(self, market_data: Dict[str, Any], profit_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        计算六维评分
        
        Args:
            market_data: 市场数据
            profit_data: 利润数据
        
        Returns:
            评分结果
        """
        # 1. 需求真实性 (0-10)
        demand_reality = self._score_demand_reality(market_data)
        
        # 2. 市场空间 (0-10)
        market_potential = self._score_market_potential(market_data)
        
        # 3. 竞争强度 (0-10) - 反向指标
        competition_difficulty = self._score_competition_difficulty(market_data)
        
        # 4. 差异化机会 (0-10)
        differentiation_opportunity = self._score_differentiation(market_data)
        
        # 5. 利润空间 (0-10)
        profit_potential = self._score_profit_potential(profit_data)
        
        # 6. 合规与风险 (0-10) - 反向指标
        compliance_risk = self._score_compliance_risk(market_data)
        
        self.scores = {
            'demand_reality': demand_reality,
            'market_potential': market_potential,
            'competition_difficulty': competition_difficulty,
            'differentiation_opportunity': differentiation_opportunity,
            'profit_potential': profit_potential,
            'compliance_risk': compliance_risk
        }
        
        # 计算总分
        self.total_score = sum(
            self.scores[dim] * weight * 10
            for dim, weight in self.WEIGHTS.items()
        )
        
        # 确定决策
        self.decision = self._determine_decision()
        
        # 确定风险等级
        self.risk_level = self._determine_risk_level()
        
        return {
            'scores': self.scores,
            'total_score': round(self.total_score, 1),
            'decision': self.decision,
            'risk_level': self.risk_level,
            'max_score': 100,
            'weights': self.WEIGHTS
        }
    
    def _score_demand_reality(self, data: Dict[str, Any]) -> float:
        """评分：需求真实性"""
        score = 5.0  # 基础分
        
        # 搜索量
        search_volume = data.get('keyword_search_volume', 0)
        if search_volume > 100000:
            score += 2.5
        elif search_volume > 50000:
            score += 1.5
        elif search_volume > 10000:
            score += 0.5
        
        # ABA 排名
        aba_rank = data.get('aba_rank', 999999)
        if aba_rank < 10000:
            score += 1.5
        elif aba_rank < 50000:
            score += 0.5
        
        # 竞品稳定出单
        avg_monthly_sales = data.get('top10_avg_monthly_sales', 0)
        if avg_monthly_sales > 1000:
            score += 1.0
        
        return min(10, max(0, score))
    
    def _score_market_potential(self, data: Dict[str, Any]) -> float:
        """评分：市场空间"""
        score = 5.0
        
        # Top 10 销量
        avg_sales = data.get('top10_avg_monthly_sales', 0)
        if avg_sales > 2000:
            score += 2.5
        elif avg_sales > 1000:
            score += 1.5
        elif avg_sales > 500:
            score += 0.5
        
        # 价格带稳定性
        price_range = data.get('main_price_range', '')
        if price_range and '-' in price_range:
            score += 1.0
        
        # 新品数量
        new_products = data.get('new_product_count', 0)
        if new_products >= 3:
            score += 1.5
        elif new_products >= 1:
            score += 0.5
        
        return min(10, max(0, score))
    
    def _score_competition_difficulty(self, data: Dict[str, Any]) -> float:
        """评分：竞争强度（反向指标）"""
        score = 5.0
        
        # Top 10 平均 Review
        avg_reviews = data.get('top10_avg_reviews', 0)
        if avg_reviews > 5000:
            score -= 2.5
        elif avg_reviews > 2000:
            score -= 1.5
        elif avg_reviews > 500:
            score -= 0.5
        else:
            score += 1.0
        
        # 品牌垄断
        brand_monopoly = data.get('has_brand_monopoly', '不确定')
        if brand_monopoly == '是':
            score -= 2.0
        elif brand_monopoly == '否':
            score += 1.5
        
        # 平均 Rating
        avg_rating = data.get('top10_avg_rating', 4.0)
        if avg_rating > 4.5:
            score -= 1.0
        elif avg_rating < 4.0:
            score += 1.0
        
        return min(10, max(0, score))
    
    def _score_differentiation(self, data: Dict[str, Any]) -> float:
        """评分：差异化机会"""
        score = 5.0
        
        # 是否有明确差评痛点
        has_pain_points = data.get('has_clear_pain_points', False)
        if has_pain_points:
            score += 2.0
        
        # 差异化方向
        diff_directions = data.get('differentiation_directions', [])
        if len(diff_directions) >= 3:
            score += 2.0
        elif len(diff_directions) >= 1:
            score += 1.0
        
        # 产品同质化程度
        homogeneity = data.get('homogeneity_level', '中等')
        if homogeneity == '低':
            score += 1.5
        elif homogeneity == '高':
            score -= 1.5
        
        return min(10, max(0, score))
    
    def _score_profit_potential(self, data: Dict[str, Any]) -> float:
        """评分：利润空间"""
        score = 5.0
        
        # 毛利率
        profit_margin = data.get('profit_margin', 0)
        if profit_margin > 40:
            score += 2.5
        elif profit_margin > 25:
            score += 1.5
        elif profit_margin > 15:
            score += 0.5
        else:
            score -= 1.5
        
        # 安全 ACoS
        safe_acos = data.get('safe_acos', 0)
        if safe_acos > 25:
            score += 2.0
        elif safe_acos > 15:
            score += 1.0
        elif safe_acos > 0:
            score += 0.5
        else:
            score -= 1.5
        
        return min(10, max(0, score))
    
    def _score_compliance_risk(self, data: Dict[str, Any]) -> float:
        """评分：合规与风险（反向指标）"""
        score = 5.0
        
        # 合规门槛
        compliance = data.get('has_compliance_barrier', '不确定')
        if compliance == '是':
            score -= 3.0
        elif compliance == '否':
            score += 2.0
        
        # 季节性
        seasonal = data.get('has_seasonality', '不确定')
        if seasonal == '是':
            score -= 1.0
        
        # 退货风险
        return_risk = data.get('return_risk', '中等')
        if return_risk == '高':
            score -= 1.5
        elif return_risk == '低':
            score += 1.0
        
        return min(10, max(0, score))
    
    def _determine_decision(self) -> str:
        """确定决策"""
        total = self.total_score
        
        # 基础决策
        if total >= 80:
            decision = 'Go'
        elif total >= 65:
            decision = 'Test'
        elif total >= 50:
            decision = 'Hold'
        else:
            decision = 'No-Go'
        
        # 强制风险规则
        compliance_score = self.scores.get('compliance_risk', 5)
        profit_score = self.scores.get('profit_potential', 5)
        competition_score = self.scores.get('competition_difficulty', 5)
        demand_score = self.scores.get('demand_reality', 5)
        
        # 规则 1: 合规风险 < 4，不得高于 Hold
        if compliance_score < 4 and decision in ['Go', 'Test']:
            decision = 'Hold'
        
        # 规则 2: 利润空间 < 4，不得高于 Hold
        if profit_score < 4 and decision in ['Go', 'Test']:
            decision = 'Hold'
        
        # 规则 3: 竞争强度 < 3，不得高于 Test
        if competition_score < 3 and decision == 'Go':
            decision = 'Test'
        
        # 规则 4: 需求真实性 < 5，不得高于 Hold
        if demand_score < 5 and decision in ['Go', 'Test']:
            decision = 'Hold'
        
        return decision
    
    def _determine_risk_level(self) -> str:
        """确定风险等级"""
        compliance_score = self.scores.get('compliance_risk', 5)
        profit_score = self.scores.get('profit_potential', 5)
        competition_score = self.scores.get('competition_difficulty', 5)
        
        if compliance_score < 4 or profit_score < 3:
            return '高风险'
        elif competition_score < 4 or profit_score < 5:
            return '中风险'
        else:
            return '低风险'
    
    def get_decision_reason(self) -> str:
        """获取决策原因"""
        reasons = []
        
        if self.decision == 'Go':
            reasons.append("综合评分优秀，各维度表现均衡")
        elif self.decision == 'Test':
            reasons.append("整体条件尚可，但存在不确定性，建议小批量验证")
        elif self.decision == 'Hold':
            reasons.append("条件不成熟，建议继续观察或等待更好时机")
        else:
            reasons.append("综合条件不足，不建议进入")
        
        # 添加具体维度说明
        if self.scores.get('compliance_risk', 5) < 4:
            reasons.append("合规风险偏高，需优先解决")
        
        if self.scores.get('profit_potential', 5) < 4:
            reasons.append("利润空间不足，难以支撑广告投入")
        
        if self.scores.get('competition_difficulty', 5) < 3:
            reasons.append("竞争过于激烈，新品难以突围")
        
        return "；".join(reasons)
    
    def get_recommendations(self) -> List[str]:
        """获取建议"""
        recommendations = []
        
        if self.decision == 'Go':
            recommendations.extend([
                "建议首批备货 500-1000 件",
                "准备 3 套广告方案，预算 $50-100/天",
                "优化 Listing，突出核心差异化卖点",
                "设置 Coupon 或 Prime 专享折扣提升转化"
            ])
        elif self.decision == 'Test':
            recommendations.extend([
                "建议首批测试 200-500 件",
                "小规模广告测试，预算 $20-50/天",
                "重点关注转化率和广告 ACoS",
                "收集用户反馈，验证差异化假设"
            ])
        elif self.decision == 'Hold':
            recommendations.extend([
                "持续监控市场变化",
                "寻找更好的供应链或差异化方案",
                "等待竞品退出或市场扩容",
                "每 2 周重新评估一次"
            ])
        else:
            recommendations.extend([
                "不建议进入该市场",
                "寻找其他类目或细分市场",
                "分析失败原因，积累选品经验"
            ])
        
        return recommendations
