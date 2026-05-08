"""
评论洞察员 Agent
分析评论情感，提取客户反馈，预警差评，生成改进建议
"""

from typing import Dict, List, Optional, Any
import pandas as pd
import re

from .base_agent import BaseAgent
from app.services.database import get_database
from app.utils.constants import AgentStatus


class ReviewAgent(BaseAgent):
    """评论洞察员 Agent"""

    def __init__(self):
        super().__init__(
            agent_id='review_agent',
            agent_name='评论洞察员',
            role='review_analyst'
        )
        self.sentiment_stats: Dict[str, Any] = {}
        self.themes: List[Dict[str, Any]] = []
        self.complaints: List[Dict[str, Any]] = []
        self.praises: List[Dict[str, Any]] = []
        self.alerts: List[Dict[str, Any]] = []

    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'load', 'name': '读取评论数据', 'description': '加载评论数据'},
            {'id': 'sentiment', 'name': '情感分析', 'description': '分析评论情感倾向'},
            {'id': 'themes', 'name': '主题提取', 'description': '提取关键主题'},
            {'id': 'complaints', 'name': '投诉识别', 'description': '识别负面反馈'},
            {'id': 'praises', 'name': '好评分析', 'description': '分析正面反馈'},
            {'id': 'alerts', 'name': '差评预警', 'description': '生成差评预警'},
            {'id': 'suggest', 'name': '改进建议', 'description': '生成产品改进建议'}
        ]

    def run(self, data: pd.DataFrame = None, asin: str = None, **kwargs) -> Dict[str, Any]:
        """
        运行评论分析完整流程

        Args:
            data: 评论数据 DataFrame
            asin: 要分析的ASIN

        Returns:
            分析结果
        """
        steps = self.get_steps()
        completed_steps = []
        findings = []

        try:
            # ========== 步骤 1: 读取评论数据 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='读取评论数据',
                progress=10,
                current_step='load',
                completed_steps=completed_steps
            )

            if data is None:
                self.set_status(status=AgentStatus.WAITING_DATA)
                return {'success': False, 'error': '没有提供评论数据'}

            self.data = data
            if asin and 'asin' in data.columns:
                review_data = data[data['asin'] == asin]
            else:
                review_data = data

            total_reviews = len(review_data)
            completed_steps = self._mark_step_complete('load', completed_steps)
            findings.append(f'分析 {total_reviews} 条评论')

            # ========== 步骤 2: 情感分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析评论情感倾向',
                progress=25,
                current_step='sentiment',
                completed_steps=completed_steps
            )

            self.sentiment_stats = self._analyze_sentiment(review_data)
            completed_steps = self._mark_step_complete('sentiment', completed_steps)
            findings.append(f"正面: {self.sentiment_stats.get('positive', 0)}%, "
                          f"负面: {self.sentiment_stats.get('negative', 0)}%")

            # ========== 步骤 3: 主题提取 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='提取关键主题',
                progress=40,
                current_step='themes',
                completed_steps=completed_steps
            )

            self.themes = self._extract_themes(review_data)
            completed_steps = self._mark_step_complete('themes', completed_steps)
            findings.append(f"提取 {len(self.themes)} 个关键主题")

            # ========== 步骤 4: 投诉识别 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='识别负面反馈',
                progress=55,
                current_step='complaints',
                completed_steps=completed_steps
            )

            self.complaints = self._identify_complaints(review_data)
            completed_steps = self._mark_step_complete('complaints', completed_steps)
            findings.append(f"识别 {len(self.complaints)} 类投诉")

            # ========== 步骤 5: 好评分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析正面反馈',
                progress=70,
                current_step='praises',
                completed_steps=completed_steps
            )

            self.praises = self._identify_praises(review_data)
            completed_steps = self._mark_step_complete('praises', completed_steps)
            findings.append(f"识别 {len(self.praises)} 类好评")

            # ========== 步骤 6: 差评预警 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='生成差评预警',
                progress=85,
                current_step='alerts',
                completed_steps=completed_steps
            )

            self.alerts = self._generate_alerts(review_data, self.complaints)
            completed_steps = self._mark_step_complete('alerts', completed_steps)
            findings.append(f"生成 {len(self.alerts)} 条预警")

            # ========== 步骤 7: 改进建议 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='生成产品改进建议',
                progress=95,
                current_step='suggest',
                completed_steps=completed_steps
            )

            suggestions = self._generate_improvement_suggestions(self.complaints, self.themes)
            completed_steps = self._mark_step_complete('suggest', completed_steps)
            findings.append(f"生成 {len(suggestions)} 条改进建议")

            # 汇总
            summary = {
                'total_reviews': total_reviews,
                'avg_rating': self._calculate_avg_rating(review_data),
                'sentiment': self.sentiment_stats,
                'themes_count': len(self.themes),
                'complaints_count': len(self.complaints),
                'praises_count': len(self.praises),
                'alerts_count': len(self.alerts),
                'suggestions_count': len(suggestions)
            }

            self._complete_successfully(findings=findings)

            # 保存到数据库
            self._save_to_database(review_data)

            return {
                'success': True,
                'summary': summary,
                'sentiment_stats': self.sentiment_stats,
                'themes': self.themes,
                'complaints': self.complaints,
                'praises': self.praises,
                'alerts': self.alerts,
                'suggestions': suggestions,
                'findings': findings
            }

        except Exception as e:
            return self._handle_error(e, "评论分析流程")

    def _analyze_sentiment(self, data: pd.DataFrame) -> Dict[str, Any]:
        """分析情感倾向"""
        total = len(data)
        if total == 0:
            return {'positive': 0, 'neutral': 0, 'negative': 0}

        positive = 0
        neutral = 0
        negative = 0

        # 基于评分和内容的情感分析
        for _, row in data.iterrows():
            rating = row.get('rating', 3)
            content = str(row.get('content', '')).lower()

            if pd.notna(rating):
                if rating >= 4:
                    positive += 1
                elif rating <= 2:
                    negative += 1
                else:
                    neutral += 1
            else:
                # 基于关键词的简单情感判断
                positive_words = ['good', 'great', 'excellent', 'love', 'perfect', 'amazing', 'best', '喜欢', '好', '棒']
                negative_words = ['bad', 'poor', 'terrible', 'worst', 'hate', 'disappointed', 'broken', '差', '坏', '失望']

                pos_count = sum(1 for w in positive_words if w in content)
                neg_count = sum(1 for w in negative_words if w in content)

                if pos_count > neg_count:
                    positive += 1
                elif neg_count > pos_count:
                    negative += 1
                else:
                    neutral += 1

        return {
            'positive': round(positive / total * 100, 1),
            'neutral': round(neutral / total * 100, 1),
            'negative': round(negative / total * 100, 1),
            'positive_count': positive,
            'neutral_count': neutral,
            'negative_count': negative
        }

    def _extract_themes(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """提取关键主题"""
        themes = []

        # 定义主题关键词
        theme_keywords = {
            '质量': ['quality', 'quality', '耐用', '结实', '做工', 'material', '材质', 'build'],
            '价格': ['price', 'value', 'worth', 'expensive', 'cheap', 'affordable', '价格', '贵', '便宜', '性价比'],
            '功能': ['feature', 'function', 'works', 'working', '功能', '好用', '效果', 'performance'],
            '尺寸': ['size', 'fit', 'fitting', '尺寸', '大小', '合适', 'fitting'],
            '包装': ['package', 'packaging', 'box', '包装', '盒子', '破损'],
            '物流': ['shipping', 'delivery', 'arrived', 'fast', '物流', '快递', '到货', '慢'],
            '服务': ['service', 'support', 'customer', '服务', '客服', '售后'],
            '外观': ['design', 'look', 'color', 'appearance', '外观', '颜色', '好看', '漂亮']
        }

        all_text = ' '.join(str(row.get('content', '')).lower() for _, row in data.iterrows())

        for theme, keywords in theme_keywords.items():
            count = sum(all_text.count(kw.lower()) for kw in keywords)
            if count > 0:
                # 计算情感倾向
                theme_reviews = []
                for _, row in data.iterrows():
                    content = str(row.get('content', '')).lower()
                    if any(kw.lower() in content for kw in keywords):
                        theme_reviews.append(row.get('rating', 3))

                avg_rating = sum(theme_reviews) / len(theme_reviews) if theme_reviews else 3
                sentiment = 'positive' if avg_rating >= 4 else 'negative' if avg_rating <= 2 else 'neutral'

                themes.append({
                    'theme': theme,
                    'mention_count': count,
                    'avg_rating': round(avg_rating, 1),
                    'sentiment': sentiment,
                    'review_count': len(theme_reviews)
                })

        # 按提及次数排序
        themes.sort(key=lambda x: x['mention_count'], reverse=True)
        return themes[:10]

    def _identify_complaints(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """识别投诉"""
        complaints = []

        # 负面评论关键词分类
        complaint_patterns = {
            '质量问题': ['broke', 'broken', 'defective', 'quality', 'cheap material', 'fell apart', '损坏', '坏了', '质量差', '不耐用'],
            '尺寸问题': ['too small', 'too big', 'doesn\'t fit', 'size wrong', '尺寸不对', '太小', '太大', '不合适'],
            '物流问题': ['late', 'delayed', 'damaged package', 'missing', 'lost', '迟到', '破损', '丢失'],
            '描述不符': ['not as described', 'different', 'misleading', 'picture different', '与描述不符', '不一样'],
            '功能问题': ['doesn\'t work', 'stopped working', 'not working', 'useless', '不好用', '没用', '坏了'],
            '价格问题': ['overpriced', 'not worth', 'expensive', '太贵', '不值', '性价比低']
        }

        for category, keywords in complaint_patterns.items():
            matching_reviews = []
            for _, row in data.iterrows():
                content = str(row.get('content', '')).lower()
                if any(kw.lower() in content for kw in keywords):
                    matching_reviews.append({
                        'rating': row.get('rating', 1),
                        'content': row.get('content', '')[:200]
                    })

            if matching_reviews:
                avg_rating = sum(r['rating'] for r in matching_reviews) / len(matching_reviews)
                complaints.append({
                    'category': category,
                    'count': len(matching_reviews),
                    'avg_rating': round(avg_rating, 1),
                    'severity': '高' if avg_rating <= 2 else '中',
                    'examples': [r['content'][:150] for r in matching_reviews[:2]]
                })

        complaints.sort(key=lambda x: x['count'], reverse=True)
        return complaints

    def _identify_praises(self, data: pd.DataFrame) -> List[Dict[str, Any]]:
        """识别好评"""
        praises = []

        praise_patterns = {
            '质量好': ['great quality', 'well made', 'durable', 'sturdy', '质量好', '耐用', '做工好'],
            '性价比高': ['great value', 'worth the price', 'affordable', 'good price', '性价比高', '划算', '值得'],
            '好用': ['works great', 'perfect', 'love it', 'amazing', '好用', '效果好', '满意'],
            '物流快': ['fast shipping', 'quick delivery', 'arrived early', '物流快', '快递快', '到货快'],
            '服务好': ['great service', 'helpful', 'responsive', '服务好', '客服好', '售后好']
        }

        for category, keywords in praise_patterns.items():
            matching_reviews = []
            for _, row in data.iterrows():
                content = str(row.get('content', '')).lower()
                if any(kw.lower() in content for kw in keywords):
                    matching_reviews.append({
                        'rating': row.get('rating', 5),
                        'content': row.get('content', '')[:200]
                    })

            if matching_reviews:
                avg_rating = sum(r['rating'] for r in matching_reviews) / len(matching_reviews)
                praises.append({
                    'category': category,
                    'count': len(matching_reviews),
                    'avg_rating': round(avg_rating, 1),
                    'examples': [r['content'][:150] for r in matching_reviews[:2]]
                })

        praises.sort(key=lambda x: x['count'], reverse=True)
        return praises

    def _generate_alerts(self, data: pd.DataFrame, complaints: List[Dict]) -> List[Dict[str, Any]]:
        """生成差评预警"""
        alerts = []

        # 检查最近差评趋势
        negative_reviews = []
        for _, row in data.iterrows():
            rating = row.get('rating', 5)
            if pd.notna(rating) and rating <= 2:
                negative_reviews.append(row)

        negative_rate = len(negative_reviews) / len(data) * 100 if len(data) > 0 else 0

        if negative_rate > 10:
            alerts.append({
                'level': '高',
                'type': '差评率过高',
                'message': f'差评率达到 {negative_rate:.1f}%，超过10%警戒线',
                'action': '立即排查产品质量和物流问题'
            })
        elif negative_rate > 5:
            alerts.append({
                'level': '中',
                'type': '差评率上升',
                'message': f'差评率 {negative_rate:.1f}%，需要关注',
                'action': '分析差评原因并改进'
            })

        # 检查特定投诉类型的预警
        for complaint in complaints:
            if complaint['count'] >= 5 and complaint['severity'] == '高':
                alerts.append({
                    'level': '高',
                    'type': f'{complaint["category"]}集中',
                    'message': f'{complaint["category"]}投诉达 {complaint["count"]} 条',
                    'action': f'优先解决{complaint["category"]}问题'
                })

        # 检查一星评价
        one_star = [r for _, r in data.iterrows() if r.get('rating') == 1]
        if len(one_star) >= 3:
            alerts.append({
                'level': '高',
                'type': '一星评价集中',
                'message': f'收到 {len(one_star)} 条一星评价',
                'action': '联系买家了解问题，改进产品'
            })

        return alerts

    def _generate_improvement_suggestions(self, complaints: List[Dict], themes: List[Dict]) -> List[Dict[str, Any]]:
        """生成改进建议"""
        suggestions = []

        # 基于投诉生成建议
        for complaint in complaints[:5]:
            category = complaint['category']
            action_map = {
                '质量问题': '加强质量管控，更换供应商或改进生产工艺',
                '尺寸问题': '优化产品尺寸描述，添加尺寸对比图',
                '物流问题': '更换物流商，加强包装防护',
                '描述不符': '优化Listing图片和描述，确保真实准确',
                '功能问题': '改进产品功能设计，增加使用说明',
                '价格问题': '评估成本结构，考虑促销活动'
            }

            suggestions.append({
                'priority': '高' if complaint['severity'] == '高' else '中',
                'category': category,
                'issue': f'{complaint["count"]} 条相关投诉',
                'suggestion': action_map.get(category, '调查原因并改进'),
                'expected_impact': '减少该类投诉'
            })

        # 基于主题趋势生成建议
        for theme in themes[:3]:
            if theme['sentiment'] == 'negative':
                suggestions.append({
                    'priority': '中',
                    'category': f'{theme["theme"]}改进',
                    'issue': f'{theme["theme"]}方面负面评价较多',
                    'suggestion': f'针对{theme["theme"]}进行专项改进',
                    'expected_impact': '提升客户满意度'
                })

        return suggestions

    def _calculate_avg_rating(self, data: pd.DataFrame) -> float:
        """计算平均评分"""
        ratings = pd.to_numeric(data['rating'], errors='coerce').dropna()
        return round(float(ratings.mean()), 1) if len(ratings) > 0 else 0.0

    def _save_to_database(self, data: pd.DataFrame):
        """保存分析数据到数据库"""
        try:
            for _, row in data.iterrows():
                record = {
                    'asin': row.get('asin', ''),
                    'product_name': row.get('product_name', ''),
                    'review_id': str(row.get('review_id', '')),
                    'reviewer_name': row.get('reviewer_name', ''),
                    'rating': row.get('rating'),
                    'title': row.get('title', ''),
                    'content': row.get('content', ''),
                    'sentiment': self._get_single_sentiment(row),
                    'verified_purchase': row.get('verified_purchase', 0),
                    'helpful_votes': row.get('helpful_votes', 0),
                    'review_date': row.get('review_date', ''),
                    'key_themes': [t['theme'] for t in self.themes[:3]],
                    'complaints': [c['category'] for c in self.complaints[:3]],
                    'praises': [p['category'] for p in self.praises[:3]]
                }
                self.db.save_review_data(record)
        except Exception as e:
            self.log_task(task='保存评论数据', status='error', error_message=str(e))

    def _get_single_sentiment(self, row) -> str:
        """获取单条评论的情感"""
        rating = row.get('rating', 3)
        if pd.notna(rating):
            if rating >= 4:
                return 'positive'
            elif rating <= 2:
                return 'negative'
        return 'neutral'

    def get_summary(self) -> Dict[str, Any]:
        """获取分析汇总"""
        return {
            'total_reviews': len(self.data) if self.data is not None else 0,
            'sentiment': self.sentiment_stats,
            'alerts_count': len(self.alerts),
            'complaints_count': len(self.complaints),
            'praises_count': len(self.praises)
        }
