"""
广告分析师 Agent
分析 Amazon 广告报表，生成优化建议
"""

from typing import Dict, List, Optional, Any, Tuple, Callable
import pandas as pd

from .base_agent import DataAgent
from app.services.database import get_database
from app.services.data_cleaner import DataCleanerService
from app.services.metrics_calculator import MetricsCalculator, calculate_all_metrics
from app.services.rules_engine import RulesEngine, generate_recommendations, AdRecommendation
from app.utils.constants import AgentStatus, Priority, RiskLevel


class AdsAgent(DataAgent):
    """广告分析师 Agent"""
    
    def __init__(self):
        super().__init__(
            agent_id='ads_agent',
            agent_name='广告分析师',
            role='analyzer'
        )
        
        # 服务实例
        self.cleaner = DataCleanerService()
        self.calculator = MetricsCalculator()
        self.rules_engine = RulesEngine()
        
        # 分析结果
        self.recommendations: List[AdRecommendation] = []
        self.summary: Dict[str, Any] = {}
    
    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'load', 'name': '读取文件', 'description': '加载广告报表'},
            {'id': 'field_mapping', 'name': '字段识别', 'description': '识别关键字段'},
            {'id': 'clean', 'name': '数据清洗', 'description': '清洗异常数据'},
            {'id': 'calculate', 'name': '指标计算', 'description': '计算 CTR/CVR/ACoS'},
            {'id': 'analyze', 'name': '异常识别', 'description': '识别问题关键词'},
            {'id': 'recommend', 'name': '动作建议', 'description': '生成优化建议'},
            {'id': 'report', 'name': '生成报告', 'description': '汇总分析结果'}
        ]
    
    def run(self, data: pd.DataFrame = None, target_acos: float = None,
            progress_callback: Callable = None, **kwargs) -> Dict[str, Any]:
        """
        运行广告分析完整流程
        
        Args:
            data: 广告数据
            target_acos: 目标 ACoS
            progress_callback: 进度回调 fn(step_name, step_index, total_steps, detail)
        
        Returns:
            分析结果
        """
        steps = self.get_steps()
        total_steps = len(steps)
        completed_steps = []
        findings = []
        
        try:
            # ========== 步骤 1: 读取文件 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='读取广告报表',
                progress=10,
                current_step='load',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始读取广告报表',
                step='读取文件',
                status='running'
            )
            
            if data is None:
                self.set_status(status=AgentStatus.WAITING_DATA)
                return {'success': False, 'error': '没有提供数据'}
            
            self.data = data
            completed_steps = self._mark_step_complete('load', completed_steps)
            self.log_task(
                task='成功读取广告报表',
                step='读取文件',
                status='completed',
                description=f'共 {len(data)} 行数据'
            )
            findings.append(f'读取 {len(data)} 行广告数据')
            if progress_callback:
                progress_callback('读取文件', 1, total_steps, f'共 {len(data)} 行数据')
            
            # ========== 步骤 2: 字段识别 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='识别报表字段',
                progress=20,
                current_step='field_mapping',
                completed_steps=completed_steps
            )
            self.log_task(
                task='识别报表字段',
                step='字段识别',
                status='running'
            )
            
            from app.utils.helpers import build_field_mapping
            mapping = build_field_mapping(data.columns.tolist())
            
            # 检查必填字段
            required_fields = ['impressions', 'clicks', 'spend', 'sales']
            missing = [f for f in required_fields if not mapping.get(f)]
            
            if missing:
                error_msg = f'缺少必填字段: {", ".join(missing)}'
                self.log_task(
                    task='字段识别失败',
                    step='字段识别',
                    status='error',
                    error_message=error_msg
                )
                return {'success': False, 'error': error_msg}
            
            completed_steps = self._mark_step_complete('field_mapping', completed_steps)
            self.log_task(
                task='字段识别完成',
                step='字段识别',
                status='completed',
                description=f'识别到 {sum(1 for v in mapping.values() if v)} 个字段'
            )
            findings.append(f'成功识别 {sum(1 for v in mapping.values() if v)} 个字段')
            if progress_callback:
                progress_callback('字段识别', 2, total_steps, f'识别 {sum(1 for v in mapping.values() if v)} 个字段')
            
            # ========== 步骤 3: 数据清洗 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='清洗广告数据',
                progress=35,
                current_step='clean',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始清洗数据',
                step='数据清洗',
                status='running'
            )
            
            self.processed_data, clean_stats = self.cleaner.clean_dataframe(data, mapping)
            completed_steps = self._mark_step_complete('clean', completed_steps)
            
            clean_desc = f"移除 {clean_stats.get('total_cleaned', 0)} 行"
            self.log_task(
                task='数据清洗完成',
                step='数据清洗',
                status='completed',
                description=clean_desc
            )
            findings.append(clean_desc)
            if progress_callback:
                progress_callback('数据清洗', 3, total_steps, clean_desc)
            
            # ========== 步骤 4: 指标计算 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='计算广告指标',
                progress=50,
                current_step='calculate',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始计算指标',
                step='指标计算',
                status='running'
            )
            
            # 更新计算器目标
            if target_acos:
                self.calculator.target_acos = target_acos
                self.rules_engine.target_acos = target_acos
            
            # 计算指标
            self.processed_data, self.summary = calculate_all_metrics(
                self.processed_data, 
                target_acos
            )
            
            completed_steps = self._mark_step_complete('calculate', completed_steps)
            
            metrics_desc = f"ACoS: {self.summary.get('overall_acos', 0):.1f}%, ROAS: {self.summary.get('overall_roas', 0):.2f}x"
            self.log_task(
                task='指标计算完成',
                step='指标计算',
                status='completed',
                description=metrics_desc
            )
            findings.append(f"整体 ACoS: {self.summary.get('overall_acos', 0):.1f}%")
            findings.append(f"整体 ROAS: {self.summary.get('overall_roas', 0):.2f}x")
            if progress_callback:
                progress_callback('指标计算', 4, total_steps, metrics_desc)
            
            # ========== 步骤 5: 异常识别 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='识别异常关键词',
                progress=70,
                current_step='analyze',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始识别异常',
                step='异常识别',
                status='running'
            )
            
            # 按关键词分组汇总
            if 'keyword' in self.processed_data.columns:
                agg_spec = {}
                for c in ['impressions', 'clicks', 'spend', 'sales', 'orders']:
                    if c in self.processed_data.columns:
                        agg_spec[c] = 'sum'
                if 'campaign' in self.processed_data.columns:
                    agg_spec['campaign'] = 'first'
                grouped = self.processed_data.groupby('keyword').agg(agg_spec).reset_index()
                
                # 添加计算指标
                metrics_data = []
                for _, row in grouped.iterrows():
                    metrics = self.calculator.calculate_ad_metrics(row)
                    metrics['keyword'] = row['keyword']
                    metrics['campaign'] = row.get('campaign', 'Unknown')
                    metrics_data.append(metrics)
                
                self.analysis_df = pd.DataFrame(metrics_data)
            else:
                self.analysis_df = self.processed_data.copy()
            
            completed_steps = self._mark_step_complete('analyze', completed_steps)
            
            anomaly_desc = f"分析 {len(self.analysis_df)} 个关键词"
            self.log_task(
                task='异常识别完成',
                step='异常识别',
                status='completed',
                description=anomaly_desc
            )
            findings.append(anomaly_desc)
            if progress_callback:
                progress_callback('异常识别', 5, total_steps, anomaly_desc)
            
            # ========== 步骤 6: 动作建议 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='生成优化建议',
                progress=85,
                current_step='recommend',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始生成建议',
                step='动作建议',
                status='running'
            )
            
            self.recommendations = self.rules_engine.evaluate_all(self.analysis_df)
            
            completed_steps = self._mark_step_complete('recommend', completed_steps)
            
            p0_count = sum(1 for r in self.recommendations if r.priority == Priority.P0)
            p1_count = sum(1 for r in self.recommendations if r.priority == Priority.P1)
            
            rec_desc = f"生成 {len(self.recommendations)} 条建议 (P0: {p0_count}, P1: {p1_count})"
            self.log_task(
                task='动作建议生成完成',
                step='动作建议',
                status='completed',
                description=rec_desc
            )
            findings.append(rec_desc)
            if progress_callback:
                progress_callback('动作建议', 6, total_steps, rec_desc)
            
            # ========== 步骤 7: 生成报告 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='汇总分析报告',
                progress=95,
                current_step='report',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始生成报告',
                step='生成报告',
                status='running'
            )
            
            # 检查是否需要确认
            needs_confirmation = [r for r in self.recommendations if r.needs_confirmation]
            if needs_confirmation:
                self.set_status(
                    status=AgentStatus.NEEDS_CONFIRMATION,
                    current_step=None,
                    completed_steps=completed_steps,
                    findings=findings
                )
                self.log_task(
                    task=f'发现 {len(needs_confirmation)} 条建议需要确认',
                    step='生成报告',
                    status='needs_confirmation'
                )
                
                # 添加审批记录
                for rec in needs_confirmation:
                    self.db.add_approval(
                        source_agent=self.agent_name,
                        priority=rec.priority,
                        action=rec.action,
                        target_object=rec.object_name,
                        reasoning=rec.reasoning,
                        risk_level=rec.risk_level
                    )
            else:
                completed_steps = self._mark_step_complete('report', completed_steps)
                self._complete_successfully(findings=findings)
                if progress_callback:
                    progress_callback('生成报告', 7, total_steps, f'{len(self.recommendations)} 条建议已生成')
            
            return {
                'success': True,
                'summary': self.summary,
                'recommendations': [r.to_dict() for r in self.recommendations],
                'data': self.processed_data.to_dict('records') if self.processed_data is not None else [],
                'needs_confirmation': len(needs_confirmation),
                'findings': findings
            }
        
        except Exception as e:
            return self._handle_error(e, "广告分析流程")
    
    def get_summary(self) -> Dict[str, Any]:
        """获取分析汇总"""
        return self.summary
    
    def get_recommendations(self) -> List[Dict[str, Any]]:
        """获取建议列表"""
        return [r.to_dict() for r in self.recommendations]
    
    def get_pending_recommendations(self) -> List[Dict[str, Any]]:
        """获取待确认的建议"""
        return [r.to_dict() for r in self.recommendations if r.needs_confirmation]
