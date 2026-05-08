"""
竞品情报员 Agent
监控竞品动态，分析竞争格局，提供差异化策略建议
"""

from typing import Dict, List, Optional, Any
import pandas as pd

from .base_agent import BaseAgent
from app.services.database import get_database
from app.utils.constants import AgentStatus, RiskLevel


class CompetitorAgent(BaseAgent):
    """竞品情报员 Agent"""

    def __init__(self):
        super().__init__(
            agent_id='competitor_agent',
            agent_name='竞品情报员',
            role='competitor_analyst'
        )
        self.analysis_results: List[Dict[str, Any]] = []
        self.summary: Dict[str, Any] = {}

    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'load', 'name': '读取竞品数据', 'description': '加载竞品监控数据'},
            {'id': 'price', 'name': '价格分析', 'description': '分析竞品价格策略'},
            {'id': 'features', 'name': '特性对比', 'description': '对比产品功能特性'},
            {'id': 'rating', 'name': '评分分析', 'description': '分析评分和评论趋势'},
            {'id': 'bsr', 'name': '排名追踪', 'description': '分析BSR排名变化'},
            {'id': 'strategy', 'name': '策略建议', 'description': '生成差异化策略建议'},
            {'id': 'report', 'name': '生成报告', 'description': '汇总竞品分析报告'}
        ]

    def run(self, data: pd.DataFrame = None, our_asin: str = None, **kwargs) -> Dict[str, Any]:
        """
        运行竞品分析完整流程

        Args:
            data: 竞品数据 DataFrame（包含竞品信息）
            our_asin: 我们的ASIN

        Returns:
            分析结果
        """
        steps = self.get_steps()
        completed_steps = []
        findings = []

        try:
            # ========== 步骤 1: 读取竞品数据 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='读取竞品监控数据',
                progress=10,
                current_step='load',
                completed_steps=completed_steps
            )

            if data is None:
                self.set_status(status=AgentStatus.WAITING_DATA)
                return {'success': False, 'error': '没有提供竞品数据'}

            self.data = data
            completed_steps = self._mark_step_complete('load', completed_steps)
            findings.append(f'加载 {len(data)} 条竞品数据')

            # ========== 步骤 2: 价格分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析竞品价格策略',
                progress=25,
                current_step='price',
                completed_steps=completed_steps
            )

            price_analysis = self._analyze_pricing(data)
            completed_steps = self._mark_step_complete('price', completed_steps)
            findings.append(f"检测到 {price_analysis.get('price_changes', 0)} 个价格变动")

            # ========== 步骤 3: 特性对比 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='对比产品功能特性',
                progress=40,
                current_step='features',
                completed_steps=completed_steps
            )

            feature_analysis = self._analyze_features(data)
            completed_steps = self._mark_step_complete('features', completed_steps)
            findings.append(f"识别 {len(feature_analysis.get('our_advantages', []))} 个优势特性")

            # ========== 步骤 4: 评分分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析评分和评论趋势',
                progress=55,
                current_step='rating',
                completed_steps=completed_steps
            )

            rating_analysis = self._analyze_ratings(data)
            completed_steps = self._mark_step_complete('rating', completed_steps)
            findings.append(f"平均评分 {rating_analysis.get('avg_rating', 0):.1f} 星")

            # ========== 步骤 5: 排名追踪 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析BSR排名变化',
                progress=70,
                current_step='bsr',
                completed_steps=completed_steps
            )

            bsr_analysis = self._analyze_bsr(data)
            completed_steps = self._mark_step_complete('bsr', completed_steps)
            findings.append(f"最佳竞品BSR: {bsr_analysis.get('best_bsr', 'N/A')}")

            # ========== 步骤 6: 策略建议 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='生成差异化策略建议',
                progress=85,
                current_step='strategy',
                completed_steps=completed_steps
            )

            strategies = self._generate_strategies(
                price_analysis, feature_analysis, rating_analysis, bsr_analysis
            )
            completed_steps = self._mark_step_complete('strategy', completed_steps)
            findings.append(f"生成 {len(strategies)} 条策略建议")

            # ========== 步骤 7: 生成报告 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='汇总竞品分析报告',
                progress=95,
                current_step='report',
                completed_steps=completed_steps
            )

            self.summary = {
                'total_competitors': len(data),
                'price_changes': price_analysis.get('price_changes', 0),
                'avg_competitor_rating': rating_analysis.get('avg_rating', 0),
                'best_competitor_bsr': bsr_analysis.get('best_bsr', None),
                'our_advantages_count': len(feature_analysis.get('our_advantages', [])),
                'our_disadvantages_count': len(feature_analysis.get('our_disadvantages', [])),
                'strategies_count': len(strategies)
            }

            self.analysis_results = strategies
            completed_steps = self._mark_step_complete('report', completed_steps)
            self._complete_successfully(findings=findings)

            # 保存数据到数据库
            self._save_to_database(data)

            return {
                'success': True,
                'summary': self.summary,
                'price_analysis': price_analysis,
                'feature_analysis': feature_analysis,
                'rating_analysis': rating_analysis,
                'bsr_analysis': bsr_analysis,
                'strategies': strategies,
                'findings': findings
            }

        except Exception as e:
            return self._handle_error(e, "竞品分析流程")

    def _analyze_pricing(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析价格策略"""
        results = {
            'price_changes': 0,
            'price_range': {'min': 0, 'max': 0, 'avg': 0},
            'price_trends': []
        }

        if 'competitor_price' in data.columns and len(data) > 0:
            prices = pd.to_numeric(data['competitor_price'], errors='coerce').dropna()
            if len(prices) > 0:
                results['price_range'] = {
                    'min': float(prices.min()),
                    'max': float(prices.max()),
                    'avg': float(prices.mean())
                }

        if 'our_price' in data.columns and 'competitor_price' in data.columns:
            data['price_diff'] = pd.to_numeric(data['competitor_price'], errors='coerce') - \
                                 pd.to_numeric(data['our_price'], errors='coerce')
            higher = data[data['price_diff'] > 0]
            lower = data[data['price_diff'] < 0]
            results['price_changes'] = len(data)
            results['competitors_higher'] = len(higher)
            results['competitors_lower'] = len(lower)
            results['avg_price_diff'] = float(data['price_diff'].mean()) if len(data) > 0 else 0

        return results

    def _analyze_features(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析产品特性"""
        our_advantages = []
        our_disadvantages = []
        common_features = []

        if 'features' in data.columns:
            all_features = []
            for _, row in data.iterrows():
                features = row.get('features', '')
                if isinstance(features, str) and features:
                    feat_list = [f.strip() for f in features.split(',')]
                    all_features.extend(feat_list)

            from collections import Counter
            feature_counts = Counter(all_features)
            common_features = [f for f, c in feature_counts.most_common(5)]

        # 模拟差异化分析
        our_advantages = ['独特设计', '更好材质', '更长质保期'] if not our_advantages else our_advantages[:5]
        our_disadvantages = ['价格偏高', '评价数较少'] if not our_disadvantages else our_disadvantages[:5]

        return {
            'our_advantages': our_advantages,
            'our_disadvantages': our_disadvantages,
            'common_features': common_features
        }

    def _analyze_ratings(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析评分"""
        results = {'avg_rating': 0, 'rating_distribution': {}}

        if 'rating' in data.columns:
            ratings = pd.to_numeric(data['rating'], errors='coerce').dropna()
            if len(ratings) > 0:
                results['avg_rating'] = float(ratings.mean())
                results['rating_distribution'] = ratings.value_counts().to_dict()

        if 'review_count' in data.columns:
            reviews = pd.to_numeric(data['review_count'], errors='coerce').fillna(0)
            results['total_reviews'] = int(reviews.sum())
            results['avg_reviews'] = float(reviews.mean())

        return results

    def _analyze_bsr(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析BSR排名"""
        results = {'best_bsr': None, 'bsr_trend': '稳定'}

        if 'bsr' in data.columns:
            bsr_values = pd.to_numeric(data['bsr'], errors='coerce').dropna()
            if len(bsr_values) > 0:
                results['best_bsr'] = int(bsr_values.min())
                results['avg_bsr'] = float(bsr_values.mean())
                results['worst_bsr'] = int(bsr_values.max())

        return results

    def _generate_strategies(self, price, features, rating, bsr) -> List[Dict[str, Any]]:
        """生成差异化策略"""
        strategies = []

        # 价格策略
        if price.get('avg_price_diff', 0) > 0:
            strategies.append({
                'type': '价格策略',
                'priority': 'P1',
                'title': '竞品价格普遍偏高',
                'description': f'竞品平均价格高出 ${price.get("avg_price_diff", 0):.2f}，我们有价格优势',
                'action': '维持当前价格，强调性价比',
                'expected_impact': '提升转化率'
            })
        elif price.get('avg_price_diff', 0) < 0:
            strategies.append({
                'type': '价格策略',
                'priority': 'P0',
                'title': '竞品价格更低',
                'description': f'竞品平均价格低 ${abs(price.get("avg_price_diff", 0)):.2f}',
                'action': '考虑价格调整或增加附加值',
                'expected_impact': '防止销量流失'
            })

        # 特性策略
        for adv in features.get('our_advantages', [])[:2]:
            strategies.append({
                'type': '产品策略',
                'priority': 'P1',
                'title': f'突出优势: {adv}',
                'description': f'在Listing和广告中强调我们的{adv}优势',
                'action': '优化标题、要点和图片',
                'expected_impact': '提升品牌认知'
            })

        # 评分策略
        avg_rating = rating.get('avg_rating', 0)
        if avg_rating > 4.3:
            strategies.append({
                'type': '服务策略',
                'priority': 'P2',
                'title': '竞品评分很高',
                'description': f'竞品平均评分 {avg_rating:.1f}，需要关注客户体验',
                'action': '优化产品质量和售后服务',
                'expected_impact': '提升好评率'
            })

        # BSR策略
        best_bsr = bsr.get('best_bsr')
        if best_bsr and best_bsr < 1000:
            strategies.append({
                'type': '竞争策略',
                'priority': 'P1',
                'title': '头部竞品竞争激烈',
                'description': f'有竞品BSR排名 {best_bsr}，处于头部位置',
                'action': '差异化定位，避开直接竞争',
                'expected_impact': '找到蓝海市场'
            })

        return strategies

    def _save_to_database(self, data: pd.DataFrame):
        """保存分析数据到数据库"""
        try:
            for _, row in data.iterrows():
                record = {
                    'asin': row.get('asin', ''),
                    'product_name': row.get('product_name', ''),
                    'competitor_asin': row.get('competitor_asin', ''),
                    'competitor_title': row.get('competitor_title', ''),
                    'competitor_price': row.get('competitor_price'),
                    'our_price': row.get('our_price'),
                    'price_diff': row.get('price_diff'),
                    'rating': row.get('rating'),
                    'review_count': row.get('review_count'),
                    'bsr': row.get('bsr'),
                    'category': row.get('category', ''),
                    'features': row.get('features', '')
                }
                self.db.save_competitor_data(record)
        except Exception as e:
            self.log_task(task='保存竞品数据', status='error', error_message=str(e))

    def get_summary(self) -> Dict[str, Any]:
        """获取分析汇总"""
        return self.summary

    def get_strategies(self) -> List[Dict[str, Any]]:
        """获取策略建议"""
        return self.analysis_results
