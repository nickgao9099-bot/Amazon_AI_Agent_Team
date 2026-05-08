"""
利润风控员 Agent
评估 SKU 利润风险，识别亏损风险
"""

from typing import Dict, List, Optional, Any
import pandas as pd

from .base_agent import DataAgent
from app.services.database import get_database
from app.services.data_cleaner import DataCleanerService
from app.services.metrics_calculator import MetricsCalculator, calculate_sku_profit
from app.services.rules_engine import ProfitRulesEngine, evaluate_profit_risk
from app.utils.constants import AgentStatus, RiskLevel


class ProfitAgent(DataAgent):
    """利润风控员 Agent"""
    
    def __init__(self):
        super().__init__(
            agent_id='profit_agent',
            agent_name='利润风控员',
            role='risk_controller'
        )
        
        # 服务实例
        self.cleaner = DataCleanerService()
        self.calculator = MetricsCalculator()
        self.rules_engine = ProfitRulesEngine()
        
        # 分析结果
        self.profit_results: List[Dict[str, Any]] = []
        self.summary: Dict[str, Any] = {}
    
    def get_steps(self) -> List[Dict[str, str]]:
        """获取执行步骤"""
        return [
            {'id': 'load', 'name': '读取成本表', 'description': '加载 SKU 成本表'},
            {'id': 'clean', 'name': '数据清洗', 'description': '清洗成本数据'},
            {'id': 'calculate', 'name': '毛利计算', 'description': '计算每个 SKU 毛利'},
            {'id': 'evaluate', 'name': '风险评估', 'description': '评估利润风险'},
            {'id': 'report', 'name': '生成报告', 'description': '汇总风险结果'}
        ]
    
    def run(
        self, 
        sku_data: pd.DataFrame = None, 
        ad_data: pd.DataFrame = None,
        safe_margin: float = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        运行利润分析完整流程
        
        Args:
            sku_data: SKU 成本数据
            ad_data: 广告数据（可选，用于交叉分析）
            safe_margin: 安全毛利率
        
        Returns:
            分析结果
        """
        steps = self.get_steps()
        completed_steps = []
        findings = []
        
        try:
            # ========== 步骤 1: 读取成本表 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='读取 SKU 成本表',
                progress=15,
                current_step='load',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始读取 SKU 成本表',
                step='读取成本表',
                status='running'
            )
            
            if sku_data is None:
                self.set_status(status=AgentStatus.WAITING_DATA)
                return {'success': False, 'error': '没有提供 SKU 成本数据'}
            
            self.data = sku_data
            completed_steps = self._mark_step_complete('load', completed_steps)
            self.log_task(
                task='成功读取成本表',
                step='读取成本表',
                status='completed',
                description=f'共 {len(sku_data)} 个 SKU'
            )
            findings.append(f'读取 {len(sku_data)} 个 SKU 的成本数据')
            
            # ========== 步骤 2: 数据清洗 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='清洗成本数据',
                progress=35,
                current_step='clean',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始清洗数据',
                step='数据清洗',
                status='running'
            )
            
            self.processed_data, clean_stats = self.cleaner.clean_dataframe(sku_data, is_sku_cost=True)
            completed_steps = self._mark_step_complete('clean', completed_steps)
            
            self.log_task(
                task='数据清洗完成',
                step='数据清洗',
                status='completed',
                description=f"清洗完成"
            )
            
            # ========== 步骤 3: 毛利计算 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='计算 SKU 毛利',
                progress=55,
                current_step='calculate',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始计算毛利',
                step='毛利计算',
                status='running'
            )
            
            if safe_margin:
                self.calculator.safe_margin = safe_margin
                self.rules_engine.safe_margin = safe_margin
            
            self.processed_data, calc_summary = calculate_sku_profit(
                self.processed_data,
                target_acos=kwargs.get('target_acos')
            )
            
            completed_steps = self._mark_step_complete('calculate', completed_steps)
            
            avg_margin = calc_summary.get('avg_margin', 0)
            margin_desc = f"平均毛利率: {avg_margin:.1f}%"
            self.log_task(
                task='毛利计算完成',
                step='毛利计算',
                status='completed',
                description=margin_desc
            )
            findings.append(margin_desc)
            
            # ========== 步骤 4: 风险评估 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='评估利润风险',
                progress=75,
                current_step='evaluate',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始风险评估',
                step='风险评估',
                status='running'
            )
            
            self.profit_results = self.rules_engine.evaluate_all_skus(
                self.processed_data,
                ad_data
            )
            
            # 统计风险分布
            high_risk = sum(1 for r in self.profit_results if r['risk_level'] == RiskLevel.HIGH)
            medium_risk = sum(1 for r in self.profit_results if r['risk_level'] == RiskLevel.MEDIUM)
            low_risk = sum(1 for r in self.profit_results if r['risk_level'] == RiskLevel.LOW)
            
            completed_steps = self._mark_step_complete('evaluate', completed_steps)
            
            risk_desc = f"高风险: {high_risk}, 中风险: {medium_risk}, 安全: {low_risk}"
            self.log_task(
                task='风险评估完成',
                step='风险评估',
                status='completed',
                description=risk_desc
            )
            findings.append(risk_desc)
            
            self.summary = {
                'total_skus': len(self.profit_results),
                'high_risk_count': high_risk,
                'medium_risk_count': medium_risk,
                'low_risk_count': low_risk,
                'avg_margin': avg_margin,
                'profitable_skus': calc_summary.get('profitable_skus', 0),
                'unprofitable_skus': calc_summary.get('unprofitable_skus', 0)
            }
            
            # ========== 步骤 5: 生成报告 ==========
            self.set_status(
                status=AgentStatus.RUNNING,
                current_task='汇总风险报告',
                progress=90,
                current_step='report',
                completed_steps=completed_steps
            )
            self.log_task(
                task='开始生成报告',
                step='生成报告',
                status='running'
            )
            
            # 检查需要确认的项
            needs_confirmation = [r for r in self.profit_results if r.get('needs_confirmation')]
            
            if needs_confirmation:
                self.set_status(
                    status=AgentStatus.NEEDS_CONFIRMATION,
                    current_step=None,
                    completed_steps=completed_steps,
                    findings=findings
                )
                self.log_task(
                    task=f'发现 {len(needs_confirmation)} 个 SKU 需要确认',
                    step='生成报告',
                    status='needs_confirmation'
                )
                
                # 添加审批记录
                for result in needs_confirmation:
                    self.db.add_approval(
                        source_agent=self.agent_name,
                        priority='P0' if result['risk_level'] == RiskLevel.HIGH else 'P1',
                        action='; '.join(result['recommendations']),
                        target_object=result['sku'],
                        reasoning='; '.join(result['issues']),
                        risk_level=result['risk_level']
                    )
            else:
                completed_steps = self._mark_step_complete('report', completed_steps)
                self._complete_successfully(findings=findings)
            
            return {
                'success': True,
                'summary': self.summary,
                'results': self.profit_results,
                'needs_confirmation': len(needs_confirmation),
                'findings': findings
            }
        
        except Exception as e:
            return self._handle_error(e, "利润分析流程")
    
    def get_summary(self) -> Dict[str, Any]:
        """获取分析汇总"""
        return self.summary
    
    def get_results(self) -> List[Dict[str, Any]]:
        """获取利润分析结果"""
        return self.profit_results
    
    def get_high_risk_skus(self) -> List[Dict[str, Any]]:
        """获取高风险 SKU 列表"""
        return [r for r in self.profit_results if r['risk_level'] == RiskLevel.HIGH]
