"""
Listing 策略师 Agent
分析Listing质量，提供优化建议，追踪关键词排名
"""

from typing import Dict, List, Optional, Any
import pandas as pd
import re

from .base_agent import BaseAgent
from app.services.database import get_database
from app.utils.constants import AgentStatus


class ListingAgent(BaseAgent):
    """Listing 策略师 Agent"""

    def __init__(self):
        super().__init__(
            agent_id='listing_agent',
            agent_name='Listing 策略师',
            role='listing_optimizer'
        )
        self.analysis_results: Dict[str, Any] = {}
        self.suggestions: List[Dict[str, Any]] = []
        self.score: float = 0.0

    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'load', 'name': '读取Listing数据', 'description': '加载Listing信息'},
            {'id': 'title', 'name': '标题分析', 'description': '分析标题质量和关键词'},
            {'id': 'bullets', 'name': '要点分析', 'description': '分析Bullet Points'},
            {'id': 'description', 'name': '描述分析', 'description': '分析产品描述'},
            {'id': 'keywords', 'name': '关键词分析', 'description': '分析搜索关键词'},
            {'id': 'images', 'name': '图片分析', 'description': '评估图片质量'},
            {'id': 'score', 'name': '综合评分', 'description': '计算Listing总分'},
            {'id': 'suggest', 'name': '优化建议', 'description': '生成优化建议'}
        ]

    def run(self, data: pd.DataFrame = None, asin: str = None, **kwargs) -> Dict[str, Any]:
        """
        运行Listing分析完整流程

        Args:
            data: Listing数据 DataFrame
            asin: 要分析的ASIN

        Returns:
            分析结果
        """
        steps = self.get_steps()
        completed_steps = []
        findings = []

        try:
            # ========== 步骤 1: 读取Listing数据 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='读取Listing数据',
                progress=10,
                current_step='load',
                completed_steps=completed_steps
            )

            if data is None:
                self.set_status(status=AgentStatus.WAITING_DATA)
                return {'success': False, 'error': '没有提供Listing数据'}

            self.data = data
            # 如果是单条数据
            if asin and 'asin' in data.columns:
                row_data = data[data['asin'] == asin]
                if len(row_data) > 0:
                    listing_data = row_data.iloc[0].to_dict()
                else:
                    listing_data = data.iloc[0].to_dict()
            else:
                listing_data = data.iloc[0].to_dict() if len(data) > 0 else {}

            completed_steps = self._mark_step_complete('load', completed_steps)
            findings.append(f'分析 ASIN: {listing_data.get("asin", "N/A")}')

            # ========== 步骤 2: 标题分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析标题质量和关键词',
                progress=20,
                current_step='title',
                completed_steps=completed_steps
            )

            title_analysis = self._analyze_title(listing_data.get('title', ''))
            completed_steps = self._mark_step_complete('title', completed_steps)
            findings.append(f'标题评分: {title_analysis.get("score", 0)}/100')

            # ========== 步骤 3: 要点分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析Bullet Points',
                progress=35,
                current_step='bullets',
                completed_steps=completed_steps
            )

            bullets_analysis = self._analyze_bullets(listing_data.get('bullet_points', ''))
            completed_steps = self._mark_step_complete('bullets', completed_steps)
            findings.append(f'要点数量: {bullets_analysis.get("count", 0)}')

            # ========== 步骤 4: 描述分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析产品描述',
                progress=45,
                current_step='description',
                completed_steps=completed_steps
            )

            desc_analysis = self._analyze_description(listing_data.get('description', ''))
            completed_steps = self._mark_step_complete('description', completed_steps)
            findings.append(f'描述长度: {desc_analysis.get("length", 0)} 字符')

            # ========== 步骤 5: 关键词分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='分析搜索关键词',
                progress=60,
                current_step='keywords',
                completed_steps=completed_steps
            )

            keywords_analysis = self._analyze_keywords(
                listing_data.get('backend_keywords', ''),
                listing_data.get('title', '')
            )
            completed_steps = self._mark_step_complete('keywords', completed_steps)
            findings.append(f'关键词覆盖率: {keywords_analysis.get("coverage", 0):.0f}%')

            # ========== 步骤 6: 图片分析 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='评估图片质量',
                progress=75,
                current_step='images',
                completed_steps=completed_steps
            )

            images_analysis = self._analyze_images(listing_data.get('images_count', 0))
            completed_steps = self._mark_step_complete('images', completed_steps)
            findings.append(f'图片数量: {images_analysis.get("count", 0)} 张')

            # ========== 步骤 7: 综合评分 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='计算Listing总分',
                progress=85,
                current_step='score',
                completed_steps=completed_steps
            )

            total_score = self._calculate_total_score(
                title_analysis, bullets_analysis, desc_analysis,
                keywords_analysis, images_analysis
            )
            self.score = total_score
            completed_steps = self._mark_step_complete('score', completed_steps)
            findings.append(f'Listing综合评分: {total_score:.0f}/100')

            # ========== 步骤 8: 优化建议 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='生成优化建议',
                progress=95,
                current_step='suggest',
                completed_steps=completed_steps
            )

            self.suggestions = self._generate_suggestions(
                title_analysis, bullets_analysis, desc_analysis,
                keywords_analysis, images_analysis, total_score
            )
            completed_steps = self._mark_step_complete('suggest', completed_steps)
            findings.append(f'生成 {len(self.suggestions)} 条优化建议')

            # 汇总结果
            self.analysis_results = {
                'title': title_analysis,
                'bullets': bullets_analysis,
                'description': desc_analysis,
                'keywords': keywords_analysis,
                'images': images_analysis,
                'total_score': total_score
            }

            self.summary = {
                'asin': listing_data.get('asin', ''),
                'product_name': listing_data.get('product_name', ''),
                'total_score': total_score,
                'score_level': '优秀' if total_score >= 80 else '良好' if total_score >= 60 else '需优化',
                'suggestions_count': len(self.suggestions),
                'title_score': title_analysis.get('score', 0),
                'bullets_count': bullets_analysis.get('count', 0),
                'images_count': images_analysis.get('count', 0),
                'keywords_coverage': keywords_analysis.get('coverage', 0)
            }

            self._complete_successfully(findings=findings)

            # 保存到数据库
            self._save_to_database(listing_data)

            return {
                'success': True,
                'summary': self.summary,
                'analysis': self.analysis_results,
                'suggestions': self.suggestions,
                'findings': findings
            }

        except Exception as e:
            return self._handle_error(e, "Listing分析流程")

    def _analyze_title(self, title: str) -> Dict[str, Any]:
        """分析标题"""
        title = str(title) if title else ''
        length = len(title)

        # Amazon标题建议长度 150-200字符
        score = 100
        issues = []

        if length < 80:
            score -= 30
            issues.append('标题过短，建议150-200字符')
        elif length > 200:
            score -= 10
            issues.append('标题过长，可能被截断')

        # 检查是否包含品牌名（简化检查）
        words = title.split()
        if len(words) < 5:
            score -= 20
            issues.append('标题词汇量不足')

        # 检查关键词（简化：假设包含产品类型词）
        common_keywords = ['for', 'with', 'and', 'portable', 'professional']
        has_keywords = any(kw in title.lower() for kw in common_keywords)
        if not has_keywords:
            score -= 10
            issues.append('建议添加功能关键词')

        score = max(0, score)

        return {
            'score': score,
            'length': length,
            'word_count': len(words),
            'issues': issues,
            'strengths': ['包含核心产品词'] if len(words) >= 5 else []
        }

    def _analyze_bullets(self, bullets: str) -> Dict[str, Any]:
        """分析Bullet Points"""
        bullets = str(bullets) if bullets else ''
        bullet_list = [b.strip() for b in bullets.split('\n') if b.strip()]

        count = len(bullet_list)
        score = 100
        issues = []

        if count < 5:
            score -= (5 - count) * 15
            issues.append(f'仅有 {count} 个要点，建议5个')

        if count > 0:
            avg_length = sum(len(b) for b in bullet_list) / count
            if avg_length < 50:
                score -= 15
                issues.append('要点描述过短')
            elif avg_length > 300:
                score -= 10
                issues.append('要点描述过长')

        score = max(0, score)

        return {
            'score': score,
            'count': count,
            'avg_length': sum(len(b) for b in bullet_list) / count if count > 0 else 0,
            'issues': issues,
            'examples': bullet_list[:2]
        }

    def _analyze_description(self, description: str) -> Dict[str, Any]:
        """分析产品描述"""
        description = str(description) if description else ''
        length = len(description)

        score = 100
        issues = []

        if length < 500:
            score -= 30
            issues.append('描述过短，建议1000+字符')
        elif length < 1000:
            score -= 15
            issues.append('描述偏短')

        # 检查HTML标签（A+内容）
        has_html = bool(re.search(r'<[a-z][^>]*>', description, re.IGNORECASE))
        if not has_html and length > 0:
            issues.append('建议添加A+内容/HTML格式')

        score = max(0, score)

        return {
            'score': score,
            'length': length,
            'has_html': has_html,
            'issues': issues
        }

    def _analyze_keywords(self, backend_keywords: str, title: str) -> Dict[str, Any]:
        """分析关键词"""
        backend = str(backend_keywords) if backend_keywords else ''
        title_str = str(title) if title else ''

        backend_list = [k.strip().lower() for k in backend.split(',') if k.strip()]

        score = 100
        issues = []

        if len(backend_list) < 10:
            score -= 20
            issues.append('后台关键词不足')

        if len(backend_list) > 250:
            score -= 10
            issues.append('后台关键词可能超出Amazon限制')

        # 检查标题中的关键词是否也在后台
        title_words = set(title_str.lower().split())
        backend_set = set(backend_list)
        overlap = len(title_words & backend_set)
        coverage = (overlap / len(title_words) * 100) if title_words else 0

        score = max(0, score)

        return {
            'score': score,
            'backend_count': len(backend_list),
            'coverage': coverage,
            'issues': issues,
            'suggested_keywords': self._suggest_keywords(title_str, backend_list)[:10]
        }

    def _suggest_keywords(self, title: str, existing: List[str]) -> List[str]:
        """建议关键词"""
        suggestions = ['best', 'premium', 'professional', 'portable', 'durable',
                       'gift', 'home', 'office', 'travel', 'outdoor']
        existing_lower = [k.lower() for k in existing]
        return [s for s in suggestions if s not in existing_lower]

    def _analyze_images(self, images_count: int) -> Dict[str, Any]:
        """分析图片"""
        count = int(images_count) if images_count else 0

        score = 100
        issues = []

        if count < 7:
            score -= (7 - count) * 10
            issues.append(f'仅有 {count} 张图片，建议7-9张')

        if count == 0:
            score = 0
            issues.append('没有图片')

        score = max(0, score)

        return {
            'score': score,
            'count': count,
            'issues': issues,
            'recommendations': [
                '主图：白底，产品占图85%',
                '场景图：展示使用场景',
                '尺寸图：标注产品尺寸',
                '细节图：展示产品细节',
                '对比图：与竞品对比',
                '包装图：展示包装内容'
            ]
        }

    def _calculate_total_score(self, title, bullets, desc, keywords, images) -> float:
        """计算总分"""
        weights = {
            'title': 0.25,
            'bullets': 0.20,
            'description': 0.15,
            'keywords': 0.20,
            'images': 0.20
        }

        total = (
            title.get('score', 0) * weights['title'] +
            bullets.get('score', 0) * weights['bullets'] +
            desc.get('score', 0) * weights['description'] +
            keywords.get('score', 0) * weights['keywords'] +
            images.get('score', 0) * weights['images']
        )

        return round(total, 1)

    def _generate_suggestions(self, title, bullets, desc, keywords, images, total_score) -> List[Dict[str, Any]]:
        """生成优化建议"""
        suggestions = []

        # 标题建议
        for issue in title.get('issues', []):
            suggestions.append({
                'category': '标题优化',
                'priority': '高' if total_score < 60 else '中',
                'issue': issue,
                'action': '修改标题',
                'expected_impact': '提升搜索可见性'
            })

        # 要点建议
        for issue in bullets.get('issues', []):
            suggestions.append({
                'category': '要点优化',
                'priority': '高',
                'issue': issue,
                'action': '重写Bullet Points',
                'expected_impact': '提升转化率'
            })

        # 描述建议
        for issue in desc.get('issues', []):
            suggestions.append({
                'category': '描述优化',
                'priority': '中',
                'issue': issue,
                'action': '扩展产品描述',
                'expected_impact': '提升买家信任'
            })

        # 图片建议
        for issue in images.get('issues', []):
            suggestions.append({
                'category': '图片优化',
                'priority': '高',
                'issue': issue,
                'action': '补充产品图片',
                'expected_impact': '提升点击率'
            })

        # 关键词建议
        for issue in keywords.get('issues', []):
            suggestions.append({
                'category': '关键词优化',
                'priority': '中',
                'issue': issue,
                'action': '补充后台关键词',
                'expected_impact': '提升自然搜索排名'
            })

        # 如果总分低，添加整体建议
        if total_score < 50:
            suggestions.insert(0, {
                'category': '整体优化',
                'priority': '紧急',
                'issue': f'Listing综合评分仅 {total_score:.0f} 分，需要全面优化',
                'action': '按照建议逐项优化',
                'expected_impact': '显著提升销量'
            })

        return suggestions

    def _save_to_database(self, listing_data: Dict[str, Any]):
        """保存分析数据到数据库"""
        try:
            record = {
                'asin': listing_data.get('asin', ''),
                'product_name': listing_data.get('product_name', ''),
                'title': listing_data.get('title', ''),
                'bullet_points': listing_data.get('bullet_points', ''),
                'description': listing_data.get('description', ''),
                'backend_keywords': listing_data.get('backend_keywords', ''),
                'images_count': listing_data.get('images_count', 0),
                'a_plus_content': listing_data.get('a_plus_content', ''),
                'rating': listing_data.get('rating'),
                'review_count': listing_data.get('review_count'),
                'keyword_rankings': listing_data.get('keyword_rankings', {}),
                'score': self.score,
                'suggestions': [s.get('issue', '') for s in self.suggestions]
            }
            self.db.save_listing_data(record)
        except Exception as e:
            self.log_task(task='保存Listing数据', status='error', error_message=str(e))

    def get_summary(self) -> Dict[str, Any]:
        """获取分析汇总"""
        return self.summary

    def get_suggestions(self) -> List[Dict[str, Any]]:
        """获取优化建议"""
        return self.suggestions
